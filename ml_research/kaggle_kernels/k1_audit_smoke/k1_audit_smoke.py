import os
import sys
import json
import time
import hashlib
import traceback
from pathlib import Path
from collections import Counter
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

WORK = Path("/kaggle/working")
LOG_FILE = WORK / "k1_run.log"

class Tee:
    def __init__(self, stream, logfile):
        self.stream = stream
        self.logfile = logfile
    def write(self, data):
        self.stream.write(data)
        self.logfile.write(data)
        self.logfile.flush()
    def flush(self):
        self.stream.flush()
        self.logfile.flush()

_log_fp = open(LOG_FILE, "w", encoding="utf-8")
sys.stdout = Tee(sys.stdout, _log_fp)
sys.stderr = Tee(sys.stderr, _log_fp)

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
POP8 = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)

def dhash_hex_from_gray(g_arr):
    # g_arr: 2D array -> resize to (9, 8) via PIL
    im = Image.fromarray(g_arr).resize((9, 8), Image.BILINEAR)
    a = np.asarray(im, dtype=np.int16)
    bits = (a[:, 1:] > a[:, :-1]).flatten()
    return np.packbits(bits).tobytes().hex()

def inspect_image(args):
    idx, path_str = args
    try:
        with open(path_str, "rb") as f:
            raw_bytes = f.read()
        md5 = hashlib.md5(raw_bytes).hexdigest()
        im0 = Image.open(__import__("io").BytesIO(raw_bytes))
        w0, h0 = im0.size
        exif = im0.getexif()
        orient = int(exif.get(274, 1)) if exif else 1
        im = ImageOps.exif_transpose(im0).convert("RGB")
        # Resize tiny copy for fast metrics + 8-way dihedral dhash
        g_small = np.asarray(im.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float32)
        # 2D discrete Laplacian variance as sharpness proxy
        lap = (
            -4.0 * g_small[1:-1, 1:-1]
            + g_small[:-2, 1:-1] + g_small[2:, 1:-1]
            + g_small[1:-1, :-2] + g_small[1:-1, 2:]
        )
        blur_var = float(np.var(lap))
        bright = float(g_small.mean())
        contrast = float(g_small.std())
        g_u8 = g_small.astype(np.uint8)
        d_hashes = []
        for k in range(4):
            rot = np.rot90(g_u8, k)
            d_hashes.append(dhash_hex_from_gray(rot))
            d_hashes.append(dhash_hex_from_gray(np.fliplr(rot)))
        # Canonical base orientation hash = d_hashes[0]
        return idx, True, md5, w0, h0, orient, blur_var, bright, contrast, d_hashes[0], d_hashes
    except Exception as e:
        return idx, False, "", -1, -1, 1, -1.0, -1.0, -1.0, "0" * 16, ["0" * 16] * 8

def build_dedup_groups(base_hexes, thr=3):
    n = len(base_hexes)
    h = np.array([int(x, 16) for x in base_hexes], dtype=np.uint64)
    parent = np.arange(n)
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for b in range(4):
        band = (h >> np.uint64(16 * b)) & np.uint64(0xFFFF)
        order = np.argsort(band, kind="stable")
        sb = band[order]
        cuts = np.flatnonzero(np.diff(sb)) + 1
        for grp in np.split(order, cuts):
            if len(grp) < 2 or len(grp) > 1500:
                continue
            x = (h[grp][:, None] ^ h[grp][None, :]).astype(np.uint64)
            d = POP8[x.view(np.uint8).reshape(len(grp), len(grp), 8)].sum(-1)
            ii, jj = np.nonzero(np.triu(d <= thr, 1))
            for a, c in zip(ii, jj):
                ra, rc = find(grp[a]), find(grp[c])
                if ra != rc:
                    parent[ra] = rc
    return np.array([find(i) for i in range(n)])

def find_dirs():
    raw_dir = None
    presplit_dir = None
    for root, dirs, _ in os.walk("/kaggle/input"):
        rl = Path(root)
        if rl.name == "Raw_Data" and len(dirs) >= 4:
            raw_dir = rl
        if "train" in dirs and "test" in dirs and rl.name == "Groundnut_Leaf_dataset":
            presplit_dir = rl
    return raw_dir, presplit_dir

def run():
    t0 = time.time()
    print("=== [1] INPUT TREE SCAN ===")
    for root, dirs, files in os.walk("/kaggle/input"):
        img_n = sum(1 for f in files if Path(f).suffix.lower() in IMG_EXT)
        other = [f for f in files if Path(f).suffix.lower() not in IMG_EXT]
        if img_n or other or len(Path(root).parts) <= 5:
            print(f"  {root} -> {img_n} imgs, {len(dirs)} dirs, other={other[:5]}")

    raw_dir, presplit_dir = find_dirs()
    print(f"Discovered Raw_Data={raw_dir}")
    print(f"Discovered PreSplit={presplit_dir}")
    assert raw_dir is not None, "Could not locate Raw_Data under /kaggle/input!"

    # Index Raw_Data
    raw_rows = []
    for p in sorted(raw_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMG_EXT:
            raw_rows.append((str(p), p.parent.name))
    df_raw = pd.DataFrame(raw_rows, columns=["path", "raw_class"])
    print(f"\n=== [2] AUDITING Raw_Data ({len(df_raw)} files) ===")
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 2)) as ex:
        res = list(ex.map(inspect_image, list(enumerate(df_raw["path"])), chunksize=32))
    res.sort(key=lambda x: x[0])

    df_raw["ok"] = [r[1] for r in res]
    df_raw["md5"] = [r[2] for r in res]
    df_raw["w0"] = [r[3] for r in res]
    df_raw["h0"] = [r[4] for r in res]
    df_raw["exif_orient"] = [r[5] for r in res]
    df_raw["blur_var"] = [r[6] for r in res]
    df_raw["brightness"] = [r[7] for r in res]
    df_raw["contrast"] = [r[8] for r in res]
    df_raw["dhash"] = [r[9] for r in res]
    raw_d4 = [r[10] for r in res]

    n_corrupt_raw = int((~df_raw["ok"]).sum())
    df_raw = df_raw[df_raw["ok"]].reset_index(drop=True)
    # Remove exact MD5 duplicates keeping first
    n_md5_dups = int(df_raw.duplicated("md5").sum())
    grps = build_dedup_groups(df_raw["dhash"].tolist(), thr=3)
    df_raw["group"] = [f"raw_g{g}" for g in grps]
    gs = df_raw.groupby("group")["group"].transform("size")
    df_raw["is_near_dup_cluster"] = gs > 1

    # Flag blur/exposure extreme outliers (< p0.5 blur or extreme brightness)
    blur_thr = float(np.percentile(df_raw["blur_var"], 1.0))
    n_low_blur = int((df_raw["blur_var"] < 15.0).sum())
    n_exif_rot = int((df_raw["exif_orient"] != 1).sum())

    # Normalize class names
    df_raw["label"] = df_raw["raw_class"].str.lower().str.replace(" ", "_").str.strip()
    from sklearn.model_selection import StratifiedGroupKFold
    sg = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
    fold = np.full(len(df_raw), -1)
    for k, (_, te) in enumerate(sg.split(df_raw, df_raw["label"], df_raw["group"])):
        fold[te] = k
    df_raw["split"] = np.where(fold == 0, "test", np.where(fold == 1, "val", "train"))

    print(f"  Corrupt dropped: {n_corrupt_raw}")
    print(f"  Exact MD5 duplicates: {n_md5_dups}")
    print(f"  EXIF non-1 orientation tags fixed: {n_exif_rot}")
    print(f"  Resolution counts: {dict(Counter(zip(df_raw['w0'], df_raw['h0'])))}")
    print(f"  Blur variance (1%/50%/99%): {np.percentile(df_raw['blur_var'], [1, 50, 99]).round(2)}")
    print(f"  Very blurry (blur_var < 15): {n_low_blur}")
    print(f"  dhash<=3 groups: {df_raw['group'].nunique()} | imgs in multi-img clusters: {int(df_raw['is_near_dup_cluster'].sum())} ({df_raw['is_near_dup_cluster'].mean():.2%})")
    print("\n  Raw_Data Cleaned Split Breakdown:")
    print(pd.crosstab(df_raw["label"], df_raw["split"], margins=True))
    df_raw.to_csv(WORK / "raw_clean_splits.csv", index=False)

    # Audit Pre-Split 10,361 archive if present
    presplit_stats = {}
    if presplit_dir is not None:
        ps_rows = []
        for split_name in ["train", "test"]:
            sdir = presplit_dir / split_name
            if sdir.exists():
                for p in sorted(sdir.rglob("*")):
                    if p.is_file() and p.suffix.lower() in IMG_EXT:
                        fn = p.name
                        kind = "aug_dr" if fn.startswith("dr_") else ("copy_suffix" if "_" in fn else "orig_num")
                        ps_rows.append((str(p), split_name, p.parent.name, fn, kind))
        df_ps = pd.DataFrame(ps_rows, columns=["path", "split", "raw_class", "filename", "fn_kind"])
        print(f"\n=== [3] AUDITING Pre-Split Archive ({len(df_ps)} images) ===")
        print(pd.crosstab(df_ps["split"], df_ps["fn_kind"], margins=True))
        with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 2)) as ex:
            ps_res = list(ex.map(inspect_image, list(enumerate(df_ps["path"])), chunksize=64))
        ps_res.sort(key=lambda x: x[0])
        df_ps["ok"] = [r[1] for r in ps_res]
        df_ps["md5"] = [r[2] for r in ps_res]
        df_ps["dhash"] = [r[9] for r in ps_res]
        # Check exact MD5 & base dhash overlap between train and test
        tr_md5 = set(df_ps.loc[df_ps["split"] == "train", "md5"])
        te_md5 = df_ps.loc[df_ps["split"] == "test", "md5"]
        md5_cross = int(te_md5.isin(tr_md5).sum())

        # Check dihedral D4 overlap: how many test images have exact D4 dhash match with train?
        tr_d4 = set()
        for r in ps_res:
            if df_ps.loc[r[0], "split"] == "train" and r[1]:
                tr_d4.update(r[10])
        te_d4_exact = 0
        for r in ps_res:
            if df_ps.loc[r[0], "split"] == "test" and r[1]:
                if any(hx in tr_d4 for hx in r[10]):
                    te_d4_exact += 1
        presplit_stats = {
            "total": int(len(df_ps)),
            "train_n": int((df_ps["split"] == "train").sum()),
            "test_n": int((df_ps["split"] == "test").sum()),
            "train_dr_n": int(((df_ps["split"] == "train") & (df_ps["fn_kind"] == "aug_dr")).sum()),
            "test_dr_n": int(((df_ps["split"] == "test") & (df_ps["fn_kind"] == "aug_dr")).sum()),
            "corrupt": int((~df_ps["ok"]).sum()),
            "exact_md5_test_in_train": md5_cross,
            "dihedral_dhash_exact_test_in_train": te_d4_exact,
        }
        print("  PreSplit stats:", presplit_stats)
        df_ps.to_csv(WORK / "presplit_audit.csv", index=False)

    # Save visual audit PNG (sample duplicate cluster + lowest-sharpness vs normal images)
    fig, axes = plt.subplots(2, 4, figsize=(10, 5.2), dpi=180)
    dup_cands = df_raw[df_raw["is_near_dup_cluster"]].sort_values("group").head(4)
    low_blur = df_raw.sort_values("blur_var").head(2)
    high_blur = df_raw.sort_values("blur_var", ascending=False).head(2)
    samples = list(dup_cands.itertuples()) + list(low_blur.itertuples()) + list(high_blur.itertuples())
    for ax, row in zip(axes.flatten(), samples):
        im = Image.open(row.path).convert("RGB").resize((224, 224))
        ax.imshow(im)
        tag = f"DUP ({row.group})" if row.is_near_dup_cluster else f"blur={row.blur_var:.1f}"
        ax.set_title(f"{row.label}\n{tag}", fontsize=8)
        ax.axis("off")
    for ax in axes.flatten()[len(samples):]:
        ax.axis("off")
    fig.suptitle("Raw_Data Audit Samples: Near-Duplicate Clusters & Sharpness Extremes", fontsize=10, fontweight="bold")
    fig.tight_layout()
    fig.savefig(WORK / "k1_audit_visuals.png", dpi=180)
    plt.close(fig)

    # GPU + 5-model smoke check
    print("\n=== [4] GPU & 5-MODEL SMOKE TEST ===")
    import subprocess
    try:
        import onnxruntime as ort
        import onnx  # noqa
    except ImportError:
        print("Installing onnx + onnxruntime...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "onnx", "onnxruntime"])
        import onnxruntime as ort
    import torch, timm
    print("PyTorch:", torch.__version__, "| timm:", timm.__version__, "| ORT:", ort.__version__)
    cuda_ok = torch.cuda.is_available()
    print("CUDA available:", cuda_ok)
    if cuda_ok:
        print("GPU:", torch.cuda.get_device_name(0), "| VRAM GB:", round(torch.cuda.get_device_properties(0).total_memory / 1e9, 2))
    assert cuda_ok, "GPU not attached! Check accelerator setting."

    ARCHS = [
        "mobilenetv2_100",
        "efficientnet_b0",
        "resnet50",
        "convnext_tiny",
        "swin_tiny_patch4_window7_224",
    ]
    model_smoke = {}
    x_dummy = torch.randn(4, 3, 224, 224, device="cuda")
    y_dummy = torch.tensor([0, 1, 2, 3], device="cuda")
    for arch in ARCHS:
        tm0 = time.time()
        m = timm.create_model(arch, pretrained=True, num_classes=5).cuda()
        params_m = round(sum(p.numel() for p in m.parameters()) / 1e6, 2)
        opt = torch.optim.AdamW(m.parameters(), lr=1e-4)
        scaler = torch.amp.GradScaler("cuda")
        with torch.amp.autocast("cuda", dtype=torch.float16):
            out = m(x_dummy)
            loss = torch.nn.functional.cross_entropy(out, y_dummy)
        opt.zero_grad()
        scaler.scale(loss).backward()
        scaler.step(opt)
        scaler.update()
        # Check ONNX export on CPU copy
        m_cpu = m.eval().cpu()
        onnx_ok = True
        try:
            op = WORK / f"_smoke_{arch}.onnx"
            try:
                torch.onnx.export(m_cpu, torch.randn(1, 3, 224, 224), str(op), opset_version=17,
                                  input_names=["input"], output_names=["output"], dynamo=False)
            except TypeError:
                torch.onnx.export(m_cpu, torch.randn(1, 3, 224, 224), str(op), opset_version=17,
                                  input_names=["input"], output_names=["output"])
            sess = ort.InferenceSession(str(op), providers=["CPUExecutionProvider"])
            _ = sess.run(None, {"input": np.random.randn(1, 3, 224, 224).astype(np.float32)})
            if op.exists():
                op.unlink()
        except Exception as oe:
            onnx_ok = f"WARN: {oe}"
        del m, m_cpu, opt, scaler
        torch.cuda.empty_cache()
        dt = round(time.time() - tm0, 2)
        model_smoke[arch] = {"params_m": params_m, "sec": dt, "onnx": onnx_ok}
        print(f"  OK {arch}: {params_m}M params | download+step+onnx={dt}s | onnx={onnx_ok}")

    summary = {
        "raw_total": int(len(df_raw)),
        "raw_corrupt": n_corrupt_raw,
        "raw_md5_dups": n_md5_dups,
        "raw_exif_rot": n_exif_rot,
        "raw_low_blur_lt15": n_low_blur,
        "raw_dhash_groups": int(df_raw["group"].nunique()),
        "raw_dup_cluster_imgs": int(df_raw["is_near_dup_cluster"].sum()),
        "raw_class_counts": df_raw["label"].value_counts().to_dict(),
        "presplit_stats": presplit_stats,
        "model_smoke": model_smoke,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    with open(WORK / "k1_summary.json", "w") as f:
        json.dump(summary, f, indent=2)
    print("\n=== K1 COMPLETE in", summary["elapsed_sec"], "s ===")

if __name__ == "__main__":
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        print("FATAL ERROR:\n", tb)
        with open(WORK / "k1_traceback.txt", "w") as f:
            f.write(tb)
        raise
