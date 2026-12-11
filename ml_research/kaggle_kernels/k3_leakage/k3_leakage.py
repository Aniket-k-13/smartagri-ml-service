import os
import sys
import io
import json
import time
import math
import random
import shutil
import traceback
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms as T
import timm
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold

WORK = Path("/kaggle/working")
CACHE_DIR = WORK / "cache_10k"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = WORK / "k3_run.log"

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
CLASSES_6 = [
    "early_leaf_spot_1",
    "early_rust_1",
    "healthy_leaf_1",
    "late_leaf_spot_1",
    "nutrition_deficiency_1",
    "rust_1",
]
C2I = {c: i for i, c in enumerate(CLASSES_6)}

def find_presplit_dir():
    for root, dirs, _ in os.walk("/kaggle/input"):
        p = Path(root)
        if p.name == "Groundnut_Leaf_dataset" and "train" in dirs and "test" in dirs:
            return p
    raise FileNotFoundError("Groundnut_Leaf_dataset not found under /kaggle/input")

def copy_cache(args):
    idx, src, split, cls = args
    dst = CACHE_DIR / f"{idx:05d}.jpg"
    try:
        if not dst.exists():
            im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
            im.save(dst, quality=94)
        return idx, True, str(dst), src, split, cls, Path(src).name
    except Exception:
        return idx, False, "", src, split, cls, Path(src).name

class ImgDS(Dataset):
    def __init__(self, paths, y, tf):
        self.p = list(paths); self.y = np.asarray(y, dtype=np.int64); self.tf = tf
    def __len__(self): return len(self.p)
    def __getitem__(self, i): return self.tf(Image.open(self.p[i]).convert("RGB")), int(self.y[i])

def train_eval(tag, arch, df_tr, df_va, df_te, seed=0, epochs=12, bs=48):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    t0 = time.time()
    K = len(CLASSES_6)
    model = timm.create_model(arch, pretrained=True, num_classes=K).cuda()
    cfg = timm.data.resolve_data_config({}, model=model)
    nrm = T.Normalize(cfg["mean"], cfg["std"])
    BIC = T.InterpolationMode.BICUBIC
    tf_ev = T.Compose([T.Resize(256, interpolation=BIC), T.CenterCrop(224), T.ToTensor(), nrm])
    tf_tr = T.Compose([T.RandomResizedCrop(224, scale=(0.5, 1.0), interpolation=BIC), T.RandomHorizontalFlip(),
                       T.RandomRotation(15), T.ColorJitter(0.2, 0.2, 0.2), T.ToTensor(), nrm])
    dl_tr = DataLoader(ImgDS(df_tr["cache"], df_tr["y"], tf_tr), batch_size=bs, shuffle=True, drop_last=True, num_workers=4, pin_memory=True, persistent_workers=True)
    dl_va = DataLoader(ImgDS(df_va["cache"], df_va["y"], tf_ev), batch_size=bs, shuffle=False, num_workers=4, pin_memory=True, persistent_workers=True)
    dl_te = DataLoader(ImgDS(df_te["cache"], df_te["y"], tf_ev), batch_size=bs, shuffle=False, num_workers=4, pin_memory=True)

    lr = 1e-4 if "convnext" in arch else 3e-4
    head = list(model.get_classifier().parameters())
    hid = {id(p) for p in head}
    body = [p for p in model.parameters() if id(p) not in hid]
    opt = torch.optim.AdamW([{"params": body, "lr": lr}, {"params": head, "lr": lr * 10.0}], weight_decay=0.05)
    steps = max(1, epochs * len(dl_tr)); warm = max(1, len(dl_tr))
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, steps - warm))))
    scaler = torch.amp.GradScaler("cuda")

    @torch.no_grad()
    def infer(dl):
        model.eval(); outs, ys = [], []
        for x, y in dl:
            with torch.amp.autocast("cuda", dtype=torch.float16):
                outs.append(model(x.cuda(non_blocking=True)).float().cpu())
            ys.append(y)
        return torch.cat(outs).numpy(), torch.cat(ys).numpy()

    best_f1, best_sd = -1.0, None
    for ep in range(epochs):
        model.train()
        for x, y in dl_tr:
            x, y = x.cuda(non_blocking=True), y.cuda(non_blocking=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                o = model(x)
            loss = F.cross_entropy(o.float(), y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt); scaler.update(); sched.step()
        lg_v, y_v = infer(dl_va)
        vf1 = float(f1_score(y_v, lg_v.argmax(1), average="macro"))
        if vf1 > best_f1:
            best_f1 = vf1
            best_sd = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best_sd)
    lg_t, y_t = infer(dl_te)
    pred = lg_t.argmax(1)
    acc = float(accuracy_score(y_t, pred))
    bacc = float(balanced_accuracy_score(y_t, pred))
    mf1 = float(f1_score(y_t, pred, average="macro"))
    cm = confusion_matrix(y_t, pred).tolist()
    print(f"  DONE {tag}: acc={acc:.4f} bacc={bacc:.4f} macro_f1={mf1:.4f} wall={time.time()-t0:.1f}s")
    del model, opt, scaler; torch.cuda.empty_cache()
    return {"tag": tag, "arch": arch, "seed": seed, "acc": acc, "bacc": bacc, "macro_f1": mf1, "cm": cm}

def run():
    ps_dir = find_presplit_dir()
    rows = []
    for sp in ["train", "test"]:
        for p in sorted((ps_dir / sp).rglob("*")):
            if p.is_file() and p.suffix.lower() in IMG_EXT:
                rows.append((str(p), sp, p.parent.name.lower()))
    print(f"=== [1] Caching {len(rows)} Pre-Split 10k images ===")
    with ThreadPoolExecutor(max_workers=16) as ex:
        res = list(ex.map(copy_cache, [(i, p, s, c) for i, (p, s, c) in enumerate(rows)]))
    res.sort(key=lambda x: x[0])
    df = pd.DataFrame(res, columns=["idx", "ok", "cache", "src", "orig_split", "label", "filename"])
    df = df[df["ok"] & df["label"].isin(C2I)].reset_index(drop=True)
    df["y"] = df["label"].map(C2I)

    print("=== [2] Extracting ResNet50 embeddings across 10,360 images ===")
    m_emb = timm.create_model("resnet50", pretrained=True, num_classes=0).eval().cuda()
    cfg = timm.data.resolve_data_config({}, model=m_emb)
    tf_emb = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), T.Normalize(cfg["mean"], cfg["std"])])
    dl = DataLoader(ImgDS(df["cache"], df["y"], tf_emb), batch_size=64, shuffle=False, num_workers=4, pin_memory=True)
    embs = []
    with torch.no_grad():
        for x, _ in dl:
            with torch.amp.autocast("cuda", dtype=torch.float16):
                embs.append(F.normalize(m_emb(x.cuda()).float(), dim=1).cpu().numpy())
    del m_emb; torch.cuda.empty_cache()
    E = np.vstack(embs)

    # Nearest-neighbor train similarity for every official test sample
    nn_sims = np.zeros(len(df), dtype=np.float32)
    nn_idx = np.full(len(df), -1, dtype=int)
    for cls in CLASSES_6:
        tr_m = np.flatnonzero((df["label"] == cls) & (df["orig_split"] == "train"))
        te_m = np.flatnonzero((df["label"] == cls) & (df["orig_split"] == "test"))
        S = E[te_m] @ E[tr_m].T
        best_j = S.argmax(axis=1)
        nn_sims[te_m] = S[np.arange(len(te_m)), best_j]
        nn_idx[te_m] = tr_m[best_j]
    te_sims = nn_sims[df["orig_split"] == "test"]
    sim_stats = {
        "n_test": int(len(te_sims)),
        "mean_nn_cos": float(te_sims.mean()),
        "median_nn_cos": float(np.median(te_sims)),
        "p90_nn_cos": float(np.percentile(te_sims, 90)),
        "frac_ge_085": float((te_sims >= 0.85).mean()),
        "frac_ge_090": float((te_sims >= 0.90).mean()),
        "frac_ge_093": float((te_sims >= 0.93).mean()),
    }
    print("  Test-to-Train Nearest-Neighbor Embedding Similarity:", sim_stats)

    # Visual pairs: top-4 highest test->train embedding matches
    te_df = df[df["orig_split"] == "test"].copy()
    te_df["nn_sim"] = nn_sims[df["orig_split"] == "test"]
    te_df["nn_tr_idx"] = nn_idx[df["orig_split"] == "test"]
    top_pairs = te_df.sort_values("nn_sim", ascending=False).head(4)
    fig, axes = plt.subplots(2, 4, figsize=(10.5, 5.2), dpi=180)
    for col_i, (_, row) in enumerate(top_pairs.iterrows()):
        tr_row = df.iloc[int(row["nn_tr_idx"])]
        axes[0, col_i].imshow(Image.open(row["cache"]))
        axes[0, col_i].set_title(f"TEST: {row['filename']}\n({row['label']})", fontsize=7.5)
        axes[0, col_i].axis("off")
        axes[1, col_i].imshow(Image.open(tr_row["cache"]))
        axes[1, col_i].set_title(f"TRAIN MATCH (cos={row['nn_sim']:.3f})\n{tr_row['filename']}", fontsize=7.5)
        axes[1, col_i].axis("off")
    fig.suptitle("Official 10k Pre-Split Leakage: Nearest Train Siblings of Official Test Images", fontsize=10, fontweight="bold")
    fig.tight_layout(); fig.savefig(WORK / "k3_nn_leakage_pairs.png", dpi=180); plt.close(fig)

    # Build embedding-clustered leak-free group split at cos >= 0.90 (within-class)
    n = len(df)
    parent = np.arange(n)
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    # Pick tightest threshold keeping reasonable cluster size <= 30
    chosen_thr = 0.90
    for thr in [0.90, 0.92, 0.94]:
        p_t = np.arange(n)
        def f2(x):
            while p_t[x] != x: p_t[x] = p_t[p_t[x]]; x = p_t[x]
            return x
        for cls in CLASSES_6:
            idxs = np.flatnonzero(df["label"] == cls)
            S = E[idxs] @ E[idxs].T
            ii, jj = np.nonzero(np.triu(S >= thr, 1))
            for a, c in zip(ii, jj):
                ra, rc = f2(int(idxs[a])), f2(int(idxs[c]))
                if ra != rc: p_t[ra] = rc
        roots = np.array([f2(i) for i in range(n)])
        _, cnts = np.unique(roots, return_counts=True)
        print(f"  10k cluster cos>={thr}: groups={len(cnts)}, max_cluster={int(cnts.max())}")
        if cnts.max() <= 60 or thr == 0.94:
            chosen_thr = thr
            df["cluster_group"] = [f"g10k_{r}" for r in roots]
            break

    sg = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)  # ~80/20 matching 7909/2451
    fold = np.full(len(df), -1)
    for k, (_, te) in enumerate(sg.split(df, df["y"], df["cluster_group"])):
        fold[te] = k
    df["clean_split"] = np.where(fold == 0, "test", np.where(fold == 1, "val", "train"))

    # Official leaky train split (carve 15% random val from orig train)
    rng = np.random.RandomState(42)
    orig_tr_idx = np.flatnonzero(df["orig_split"] == "train")
    rng.shuffle(orig_tr_idx)
    n_va = int(0.15 * len(orig_tr_idx))
    df["official_split"] = "train"
    df.loc[orig_tr_idx[:n_va], "official_split"] = "val"
    df.loc[df["orig_split"] == "test", "official_split"] = "test"

    tr_o = df[df["official_split"] == "train"]; va_o = df[df["official_split"] == "val"]; te_o = df[df["official_split"] == "test"]
    tr_g = df[df["clean_split"] == "train"]; va_g = df[df["clean_split"] == "val"]; te_g = df[df["clean_split"] == "test"]

    print(f"\n=== [3] Running Official Pre-Split vs Clustered Group-Split (2 archs x 3 seeds) ===")
    runs = []
    for arch in ["mobilenetv2_100", "resnet50"]:
        for seed in [0, 1, 2]:
            runs.append(train_eval(f"{arch}__official_leaky__s{seed}", arch, tr_o, va_o, te_o, seed=seed))
            runs.append(train_eval(f"{arch}__clustered_clean__s{seed}", arch, tr_g, va_g, te_g, seed=seed))

    df_out = pd.DataFrame([{"tag": r["tag"], "arch": r["arch"],
                            "regime": "official_leaky" if "official" in r["tag"] else "clustered_clean",
                            "seed": r["seed"], "acc": r["acc"], "bacc": r["bacc"], "macro_f1": r["macro_f1"]} for r in runs])
    df_out.to_csv(WORK / "k3_runs.csv", index=False)
    summ = df_out.groupby(["arch", "regime"], as_index=False).agg(
        acc_mean=("acc", "mean"), acc_std=("acc", "std"),
        f1_mean=("macro_f1", "mean"), f1_std=("macro_f1", "std")
    )
    summ.to_csv(WORK / "k3_summary.csv", index=False)
    print("\n=== K3 SUMMARY ===\n", summ.round(4).to_string(index=False))
    json.dump({"sim_stats": sim_stats, "chosen_cos_thr": chosen_thr, "n_groups": int(df["cluster_group"].nunique()), "runs": runs},
              open(WORK / "k3_full.json", "w"), indent=1)
    shutil.rmtree(CACHE_DIR, ignore_errors=True)
    print("=== K3 CLEANED CACHE & FINISHED ===")

if __name__ == "__main__":
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        print("FATAL ERROR:\n", tb)
        with open(WORK / "k3_traceback.txt", "w") as f:
            f.write(tb)
        raise
