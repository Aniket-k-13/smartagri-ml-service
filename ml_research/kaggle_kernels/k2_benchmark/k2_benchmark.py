import os
import sys
import io
import json
import time
import math
import random
import hashlib
import subprocess
import traceback
from pathlib import Path
from collections import Counter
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
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedGroupKFold, StratifiedKFold

WORK = Path("/kaggle/working")
CACHE_DIR = WORK / "cache_raw_256"
RUNS_DIR = WORK / "runs"
CKPT_DIR = WORK / "ckpts"
for d in (CACHE_DIR, RUNS_DIR, CKPT_DIR):
    d.mkdir(parents=True, exist_ok=True)

LOG_FILE = WORK / "k2_run.log"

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
CLASSES = ["early_leaf_spot", "healthy_leaf", "late_leaf_spot", "nutrition_deficiency", "rust"]
PRETTY = ["Early Leaf Spot", "Healthy Leaf", "Late Leaf Spot", "Nutrition Defic.", "Rust"]
C2I = {c: i for i, c in enumerate(CLASSES)}

def norm_cls(name):
    return name.lower().strip().replace(" ", "_")

def find_raw_dir():
    for root, dirs, _ in os.walk("/kaggle/input"):
        p = Path(root)
        if p.name == "Raw_Data" and len(dirs) >= 4:
            return p
    raise FileNotFoundError("Raw_Data directory not found under /kaggle/input")

def dhash_u64(im_gray_u8):
    g = np.asarray(Image.fromarray(im_gray_u8).resize((9, 8), Image.BILINEAR), dtype=np.int16)
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    return int.from_bytes(np.packbits(bits).tobytes(), "big")

def cache_one(args):
    idx, src_str, cls_name = args
    dst = CACHE_DIR / f"{idx:05d}.jpg"
    try:
        with open(src_str, "rb") as f:
            b = f.read()
        md5 = hashlib.md5(b).hexdigest()
        im0 = Image.open(io.BytesIO(b))
        w0, h0 = im0.size
        im = ImageOps.exif_transpose(im0).convert("RGB")
        w, h = im.size
        s = 256.0 / min(w, h)
        if s < 1.0:
            im = im.resize((max(256, round(w * s)), max(256, round(h * s))), Image.BICUBIC)
        if not dst.exists():
            im.save(dst, quality=94)
        g64 = np.asarray(im.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float32)
        lap = -4.0 * g64[1:-1, 1:-1] + g64[:-2, 1:-1] + g64[2:, 1:-1] + g64[1:-1, :-2] + g64[1:-1, 2:]
        blur_var = float(np.var(lap))
        dh = dhash_u64(g64.astype(np.uint8))
        return idx, True, str(dst), src_str, cls_name, md5, w0, h0, blur_var, dh
    except Exception:
        return idx, False, "", src_str, cls_name, "", -1, -1, -1.0, 0

def cluster_by_dhash_and_emb(df, emb, dhash_thr=4, cos_thr=0.955):
    n = len(df)
    parent = np.arange(n)
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    def union(a, b):
        ra, rc = find(a), find(b)
        if ra != rc:
            parent[ra] = rc

    # 1. 4-band dhash clustering (global)
    h = df["dhash_u64"].values.astype(np.uint64)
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
            ii, jj = np.nonzero(np.triu(d <= dhash_thr, 1))
            for a, c in zip(ii, jj):
                union(int(grp[a]), int(grp[c]))

    # 2. Within-class embedding cosine similarity (catches slightly shifted burst shots)
    # Adaptive safety: if cos_thr causes max cluster > 15, tighten until clean
    labels = df["label"].values
    for thr in [cos_thr, 0.965, 0.975, 0.985]:
        p_test = parent.copy()
        def f2(x):
            while p_test[x] != x:
                p_test[x] = p_test[p_test[x]]
                x = p_test[x]
            return x
        for cls in CLASSES:
            idxs = np.flatnonzero(labels == cls)
            if len(idxs) < 2:
                continue
            E = emb[idxs]
            sim = E @ E.T
            ii, jj = np.nonzero(np.triu(sim >= thr, 1))
            for a, c in zip(ii, jj):
                ra, rc = f2(int(idxs[a])), f2(int(idxs[c]))
                if ra != rc:
                    p_test[ra] = rc
        roots = np.array([f2(i) for i in range(n)])
        _, cnts = np.unique(roots, return_counts=True)
        max_sz = int(cnts.max())
        print(f"  Clustering check cos_thr={thr:.3f} -> groups={len(cnts)}, max_cluster={max_sz}, dup_imgs={int(cnts[cnts>1].sum())}")
        if max_sz <= 15 or thr == 0.985:
            return roots, thr
    return np.array([find(i) for i in range(n)]), 1.0

class ImgDS(Dataset):
    def __init__(self, paths, y, tf):
        self.p = list(paths)
        self.y = np.asarray(y, dtype=np.int64)
        self.tf = tf
    def __len__(self):
        return len(self.p)
    def __getitem__(self, i):
        return self.tf(Image.open(self.p[i]).convert("RGB")), int(self.y[i])

def softmax_np(z):
    z = z - z.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)

def compute_ece(probs, y, n_bins=15):
    conf = probs.max(axis=1)
    pred = probs.argmax(axis=1)
    acc = (pred == y).astype(float)
    edges = np.linspace(0, 1, n_bins + 1)
    ece = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            ece += float(m.mean()) * abs(float(acc[m].mean()) - float(conf[m].mean()))
    return float(ece)

def fit_temperature(val_logits, val_y):
    lg = torch.tensor(val_logits, dtype=torch.float32)
    yy = torch.tensor(val_y, dtype=torch.long)
    log_t = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([log_t], lr=0.1, max_iter=100)
    def closure():
        opt.zero_grad()
        loss = F.cross_entropy(lg / log_t.exp(), yy)
        loss.backward()
        return loss
    opt.step(closure)
    return float(log_t.exp().clamp(0.05, 20.0).item())

def eval_metrics(logits, y, T_scale=1.0):
    probs = softmax_np(logits / T_scale)
    pred = probs.argmax(axis=1)
    acc = float(accuracy_score(y, pred))
    bacc = float(balanced_accuracy_score(y, pred))
    macro_f1 = float(f1_score(y, pred, average="macro", zero_division=0))
    weighted_f1 = float(f1_score(y, pred, average="weighted", zero_division=0))
    ece = compute_ece(probs, y)
    nll = float(-np.log(probs[np.arange(len(y)), y] + 1e-12).mean())
    try:
        auc_ovr = float(roc_auc_score(y, probs, multi_class="ovr", average="macro"))
    except Exception:
        auc_ovr = float("nan")
    prec, rec, f1_cls, sup = precision_recall_fscore_support(y, pred, labels=list(range(len(CLASSES))), zero_division=0)
    cm = confusion_matrix(y, pred, labels=list(range(len(CLASSES))))
    return {
        "acc": acc, "bacc": bacc, "macro_f1": macro_f1, "weighted_f1": weighted_f1,
        "ece": ece, "nll": nll, "auc_ovr": auc_ovr,
        "per_class_prec": prec.tolist(), "per_class_rec": rec.tolist(),
        "per_class_f1": f1_cls.tolist(), "per_class_sup": sup.tolist(),
        "cm": cm.tolist(),
    }

TRANSFORMERISH = ("vit", "deit", "swin", "convnext")

def train_one(tag, arch, pretrain, loss_name, df_tr, df_va, df_te, seed=0, epochs=15, bs=32, save_ckpt=False):
    out_dir = RUNS_DIR / tag
    res_file = out_dir / "results.json"
    if res_file.exists():
        print(f"SKIP (cached): {tag}")
        return json.load(open(res_file))
    out_dir.mkdir(parents=True, exist_ok=True)

    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    t0 = time.time()
    K = len(CLASSES)
    kw = {"img_size": 224} if "swin" in arch or "vit" in arch else {}
    try:
        model = timm.create_model(arch, pretrained=pretrain, num_classes=K, **kw)
    except TypeError:
        model = timm.create_model(arch, pretrained=pretrain, num_classes=K)
    model = model.cuda()

    cfg = timm.data.resolve_data_config({}, model=model)
    mean, std = cfg["mean"], cfg["std"]
    params_m = sum(p.numel() for p in model.parameters()) / 1e6

    BIC = T.InterpolationMode.BICUBIC
    nrm = T.Normalize(mean, std)
    tf_ev = T.Compose([T.Resize(256, interpolation=BIC), T.CenterCrop(224), T.ToTensor(), nrm])
    tf_tr = T.Compose([
        T.RandomResizedCrop(224, scale=(0.5, 1.0), interpolation=BIC),
        T.RandomHorizontalFlip(),
        T.RandomVerticalFlip(0.25),
        T.RandomRotation(20),
        T.ColorJitter(0.25, 0.25, 0.2, 0.02),
        T.ToTensor(),
        nrm,
    ])

    dl_tr = DataLoader(ImgDS(df_tr["cache_path"], df_tr["y"], tf_tr), batch_size=bs, shuffle=True,
                       drop_last=True, num_workers=4, pin_memory=True, persistent_workers=True)
    dl_va = DataLoader(ImgDS(df_va["cache_path"], df_va["y"], tf_ev), batch_size=bs, shuffle=False,
                       num_workers=4, pin_memory=True)
    dl_te = DataLoader(ImgDS(df_te["cache_path"], df_te["y"], tf_ev), batch_size=bs, shuffle=False,
                       num_workers=4, pin_memory=True)

    cnt = df_tr["y"].value_counts().reindex(range(K)).fillna(1).values.astype(np.float32)
    wts = torch.tensor(cnt.sum() / (K * cnt), dtype=torch.float32, device="cuda") if loss_name in ("wce", "wfocal") else None

    def criterion(logits, y):
        if loss_name in ("focal", "wfocal"):
            lp = F.log_softmax(logits.float(), dim=1)
            lpt = lp.gather(1, y[:, None])[:, 0]
            pt = lpt.exp()
            w = wts[y] if wts is not None else 1.0
            return (w * (-(1.0 - pt) ** 2.0 * lpt)).mean()
        return F.cross_entropy(logits.float(), y, weight=wts, label_smoothing=0.05 if loss_name == "ce_ls" else 0.0)

    lr = 1e-3 if not pretrain else (1e-4 if any(k in arch for k in TRANSFORMERISH) else 3e-4)
    head = list(model.get_classifier().parameters())
    hid = {id(p) for p in head}
    body = [p for p in model.parameters() if id(p) not in hid]
    hm = 1.0 if not pretrain else 10.0
    opt = torch.optim.AdamW([{"params": body, "lr": lr}, {"params": head, "lr": lr * hm}], weight_decay=0.05)
    total_steps = max(1, epochs * len(dl_tr))
    warm = max(1, len(dl_tr))
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, total_steps - warm)))
    )
    scaler = torch.amp.GradScaler("cuda")

    @torch.no_grad()
    def infer_dl(dl):
        model.eval()
        outs, ys = [], []
        for x, y in dl:
            x = x.cuda(non_blocking=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                outs.append(model(x).float().cpu())
            ys.append(y)
        return torch.cat(outs).numpy(), torch.cat(ys).numpy()

    best_f1, bad, best_sd = -1.0, 0, None
    hist = []
    for ep in range(epochs):
        model.train()
        ep_loss = 0.0
        for x, y in dl_tr:
            x = x.cuda(non_blocking=True)
            y = y.cuda(non_blocking=True)
            with torch.amp.autocast("cuda", dtype=torch.float16):
                o = model(x)
            loss = criterion(o, y)
            opt.zero_grad(set_to_none=True)
            scaler.scale(loss).backward()
            scaler.unscale_(opt)
            nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(opt); scaler.update(); sched.step()
            ep_loss += float(loss.item())
        lg_va, y_va = infer_dl(dl_va)
        m_va = eval_metrics(lg_va, y_va)
        hist.append({
            "epoch": ep + 1, "train_loss": ep_loss / len(dl_tr),
            "val_acc": m_va["acc"], "val_f1": m_va["macro_f1"], "val_ece": m_va["ece"]
        })
        print(f"  [{tag}] ep{ep+1:02d} loss={hist[-1]['train_loss']:.4f} val_acc={m_va['acc']:.4f} val_f1={m_va['macro_f1']:.4f}")
        if m_va["macro_f1"] > best_f1:
            best_f1, bad = m_va["macro_f1"], 0
            best_sd = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= 6:
                print(f"  [{tag}] early stop at ep{ep+1}")
                break

    model.load_state_dict(best_sd)
    if save_ckpt:
        torch.save(best_sd, CKPT_DIR / f"{tag}.pt")

    lg_va, y_va = infer_dl(dl_va)
    T_opt = fit_temperature(lg_va, y_va)
    lg_te, y_te = infer_dl(dl_te)
    m_te = eval_metrics(lg_te, y_te, T_scale=1.0)
    m_te_T = eval_metrics(lg_te, y_te, T_scale=T_opt)

    # Background shortcut / border-only vs center-only test!
    # Mask center 60% of 224x224 image -> border-only patch (tests background shortcut!)
    # Mask outer 20% border -> center-focused leaf patch
    def tf_masked(mode):
        def _fn(im):
            im2 = T.Resize(256, interpolation=BIC)(im)
            im2 = T.CenterCrop(224)(im2)
            arr = np.asarray(im2, dtype=np.uint8).copy()
            if mode == "border_only":
                arr[45:179, 45:179, :] = 128  # occlude center 60% leaf region
            elif mode == "center_only":
                mask = np.zeros_like(arr)
                mask[22:202, 22:202, :] = arr[22:202, 22:202, :]
                arr = mask
            return nrm(T.ToTensor()(Image.fromarray(arr)))
        return _fn

    lg_bg, _ = infer_dl(DataLoader(ImgDS(df_te["cache_path"], df_te["y"], tf_masked("border_only")), batch_size=bs, num_workers=0))
    lg_fg, _ = infer_dl(DataLoader(ImgDS(df_te["cache_path"], df_te["y"], tf_masked("center_only")), batch_size=bs, num_workers=0))
    bg_acc = float(accuracy_score(y_te, lg_bg.argmax(1)))
    fg_acc = float(accuracy_score(y_te, lg_fg.argmax(1)))

    # ONNX export + CPU latency check on first seed
    onnx_mb, onnx_ms = None, None
    if seed == 0 and pretrain and loss_name == "ce":
        try:
            import onnxruntime as ort
            op = CKPT_DIR / f"{arch}.onnx"
            m_cpu = model.eval().cpu()
            try:
                torch.onnx.export(m_cpu, torch.randn(1, 3, 224, 224), str(op), opset_version=17,
                                  input_names=["input"], output_names=["output"], dynamo=False)
            except TypeError:
                torch.onnx.export(m_cpu, torch.randn(1, 3, 224, 224), str(op), opset_version=17,
                                  input_names=["input"], output_names=["output"])
            onnx_mb = round(sum(p.stat().st_size for p in CKPT_DIR.glob(f"{arch}.onnx*")) / (1024 * 1024), 2)
            sess = ort.InferenceSession(str(op), providers=["CPUExecutionProvider"])
            inp = sess.get_inputs()[0].name
            xin = np.random.randn(1, 3, 224, 224).astype(np.float32)
            for _ in range(10):
                sess.run(None, {inp: xin})
            ts = []
            for _ in range(50):
                s0 = time.perf_counter()
                sess.run(None, {inp: xin})
                ts.append((time.perf_counter() - s0) * 1000)
            onnx_ms = round(float(np.mean(ts)), 2)
        except Exception as oe:
            print("  ONNX bench warn:", oe)

    np.savez_compressed(out_dir / "test_logits.npz", logits=lg_te.astype(np.float16), y=y_te, paths=df_te["cache_path"].values)
    res = {
        "tag": tag, "arch": arch, "pretrain": pretrain, "loss": loss_name, "seed": seed,
        "params_m": round(params_m, 2), "epochs_ran": len(hist), "wall_sec": round(time.time() - t0, 1),
        "test_acc": m_te["acc"], "test_bacc": m_te["bacc"], "test_macro_f1": m_te["macro_f1"],
        "test_weighted_f1": m_te["weighted_f1"], "test_auc_ovr": m_te["auc_ovr"],
        "test_ece": m_te["ece"], "test_ece_T": m_te_T["ece"], "T_opt": round(T_opt, 3),
        "border_only_acc": round(bg_acc, 4), "center_only_acc": round(fg_acc, 4),
        "onnx_mb": onnx_mb, "onnx_cpu_ms": onnx_ms,
        "cm": m_te["cm"], "per_class_prec": m_te["per_class_prec"],
        "per_class_rec": m_te["per_class_rec"], "per_class_f1": m_te["per_class_f1"],
        "per_class_sup": m_te["per_class_sup"], "hist": hist,
    }
    tmp = out_dir / "results.json.tmp"
    json.dump(res, open(tmp, "w"), indent=2)
    os.replace(tmp, res_file)
    print(f"DONE {tag}: test_acc={m_te['acc']:.4f} f1={m_te['macro_f1']:.4f} ece={m_te['ece']:.3f}->{m_te_T['ece']:.3f} border_acc={bg_acc:.3f} wall={res['wall_sec']}s")
    del model, opt, scaler
    torch.cuda.empty_cache()
    return res

def generate_gradcam(df_te, arch, ckpt_path, out_png):
    model = timm.create_model(arch, pretrained=False, num_classes=len(CLASSES))
    model.load_state_dict(torch.load(ckpt_path, map_location="cpu"))
    model = model.eval().cuda()
    cfg = timm.data.resolve_data_config({}, model=model)
    nrm = T.Normalize(cfg["mean"], cfg["std"])
    tf_ev = T.Compose([T.Resize(256, interpolation=T.InterpolationMode.BICUBIC), T.CenterCrop(224), T.ToTensor(), nrm])
    tf_vis = T.Compose([T.Resize(256, interpolation=T.InterpolationMode.BICUBIC), T.CenterCrop(224)])

    # Pick target conv layer reliably
    if "convnext" in arch:
        tlayer = model.stages[-1]
    elif "resnet" in arch:
        tlayer = model.layer4[-1]
    else:
        tlayer = model.conv_head

    acts, grads = [], []
    h1 = tlayer.register_forward_hook(lambda m, i, o: acts.append(o))
    h2 = tlayer.register_full_backward_hook(lambda m, gi, go: grads.append(go[0]))

    # Find predictions on test set to pick 4 correct (diverse classes) + 4 misclassified (esp early_leaf_spot vs healthy)
    preds, confs = [], []
    with torch.no_grad():
        for p in df_te["cache_path"]:
            x = tf_ev(Image.open(p).convert("RGB")).unsqueeze(0).cuda()
            pr = F.softmax(model(x), dim=1)[0].cpu().numpy()
            preds.append(int(pr.argmax())); confs.append(float(pr.max()))
    df_tmp = df_te.copy().reset_index(drop=True)
    df_tmp["pred"] = preds; df_tmp["conf"] = confs
    correct = df_tmp[df_tmp["y"] == df_tmp["pred"]].sort_values("conf", ascending=False)
    wrong = df_tmp[df_tmp["y"] != df_tmp["pred"]].sort_values("conf", ascending=False)
    sel = []
    for cls_i in [0, 1, 2, 4]:
        sub = correct[correct["y"] == cls_i]
        if len(sub):
            sel.append(sub.iloc[0])
    for _, row in wrong.head(4).iterrows():
        sel.append(row)

    fig, axes = plt.subplots(2, 4, figsize=(11, 5.6), dpi=200)
    for ax, row in zip(axes.flatten(), sel):
        acts.clear(); grads.clear()
        im_orig = Image.open(row["cache_path"]).convert("RGB")
        im_crop = np.asarray(tf_vis(im_orig), dtype=np.float32) / 255.0
        x = tf_ev(im_orig).unsqueeze(0).cuda().requires_grad_(True)
        out = model(x)
        cls_p = int(row["pred"])
        model.zero_grad()
        out[0, cls_p].backward()
        A = acts[0].detach()[0]  # expect C x H x W
        G = grads[0].detach()[0]
        if A.ndim == 3 and A.shape[0] <= 14 and A.shape[2] >= 64:
            A = A.permute(2, 0, 1)
            G = G.permute(2, 0, 1)
        w = G.mean(dim=(1, 2), keepdim=True)
        cam = F.relu((w * A).sum(dim=0)).cpu().numpy()
        cam = cam / (cam.max() + 1e-8)
        cam_im = np.asarray(Image.fromarray((cam * 255).astype(np.uint8)).resize((224, 224), Image.BILINEAR), dtype=np.float32) / 255.0
        heat = plt.cm.jet(cam_im)[:, :, :3]
        overlay = np.clip(0.58 * im_crop + 0.42 * heat, 0, 1)
        ax.imshow(overlay)
        ok = "OK" if row["y"] == row["pred"] else "ERR"
        ax.set_title(f"[{ok}] True: {PRETTY[int(row['y'])]}\nPred: {PRETTY[cls_p]} ({row['conf']:.2f})", fontsize=7.5)
        ax.axis("off")
    for ax in axes.flatten()[len(sel):]:
        ax.axis("off")
    h1.remove(); h2.remove()
    fig.suptitle(f"Grad-CAM Visual Evidence ({arch}): Correct Lesion Focus vs Misclassifications", fontsize=10, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_png, dpi=200)
    plt.close(fig)

def run():
    t_all = time.time()
    try:
        import onnxruntime  # noqa
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "onnx", "onnxruntime"])

    raw_dir = find_raw_dir()
    print("Found Raw_Data:", raw_dir)
    rows = []
    for p in sorted(raw_dir.rglob("*")):
        if p.is_file() and p.suffix.lower() in IMG_EXT:
            rows.append((str(p), norm_cls(p.parent.name)))
    print(f"=== [1] Caching {len(rows)} Raw_Data images to local SSD ===")
    tasks = [(i, p, c) for i, (p, c) in enumerate(rows)]
    with ThreadPoolExecutor(max_workers=16) as ex:
        res = list(ex.map(cache_one, tasks))
    res.sort(key=lambda x: x[0])
    df = pd.DataFrame(res, columns=["idx", "ok", "cache_path", "src", "label", "md5", "w0", "h0", "blur_var", "dhash_u64"])
    df = df[df["ok"]].reset_index(drop=True)
    df["y"] = df["label"].map(C2I)

    # Extract frozen ResNet50 L2 embeddings on GPU for burst-shot duplicate audit
    print("=== [2] Extracting ResNet50 embeddings for burst near-duplicate clustering ===")
    m_emb = timm.create_model("resnet50", pretrained=True, num_classes=0).eval().cuda()
    cfg = timm.data.resolve_data_config({}, model=m_emb)
    tf_emb = T.Compose([T.Resize(256), T.CenterCrop(224), T.ToTensor(), T.Normalize(cfg["mean"], cfg["std"])])
    dl_emb = DataLoader(ImgDS(df["cache_path"], df["y"], tf_emb), batch_size=64, shuffle=False, num_workers=4, pin_memory=True)
    embs = []
    with torch.no_grad():
        for x, _ in dl_emb:
            with torch.amp.autocast("cuda", dtype=torch.float16):
                z = F.normalize(m_emb(x.cuda()).float(), dim=1)
            embs.append(z.cpu().numpy())
    del m_emb; torch.cuda.empty_cache()
    E = np.vstack(embs)

    roots, used_cos = cluster_by_dhash_and_emb(df, E, dhash_thr=4, cos_thr=0.955)
    df["group"] = [f"g{r}" for r in roots]
    gs = df.groupby("group")["group"].transform("size")
    df["cluster_size"] = gs

    # Fixed leak-free StratifiedGroupKFold 70/15/15 split (5/7 train, 1/7 val, 1/7 test)
    sg = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=42)
    fold = np.full(len(df), -1)
    for k, (_, te) in enumerate(sg.split(df, df["y"], df["group"])):
        fold[te] = k
    df["clean_split"] = np.where(fold == 0, "test", np.where(fold == 1, "val", "train"))

    # Naive ungrouped image-level split (for leakage ablation comparison)
    skf = StratifiedKFold(n_splits=7, shuffle=True, random_state=42)
    nfold = np.full(len(df), -1)
    for k, (_, te) in enumerate(skf.split(df, df["y"])):
        nfold[te] = k
    df["naive_split"] = np.where(nfold == 0, "test", np.where(nfold == 1, "val", "train"))
    df.to_csv(WORK / "k2_cleaned_metadata.csv", index=False)

    n_dup_imgs = int((df["cluster_size"] > 1).sum())
    n_leaked_naive = 0
    for _, grp_df in df[df["cluster_size"] > 1].groupby("group"):
        if grp_df["naive_split"].nunique() > 1:
            n_leaked_naive += len(grp_df)
    print(f"Audit: total={len(df)} unique_groups={df['group'].nunique()} imgs_in_dup_clusters={n_dup_imgs} ({n_dup_imgs/len(df):.2%}), naive_split_leaked_cluster_imgs={n_leaked_naive}")

    tr_c = df[df["clean_split"] == "train"].reset_index(drop=True)
    va_c = df[df["clean_split"] == "val"].reset_index(drop=True)
    te_c = df[df["clean_split"] == "test"].reset_index(drop=True)

    tr_n = df[df["naive_split"] == "train"].reset_index(drop=True)
    va_n = df[df["naive_split"] == "val"].reset_index(drop=True)
    te_n = df[df["naive_split"] == "test"].reset_index(drop=True)

    # Save visual verification of embedding+dhash duplicate clusters
    dup_df = df[df["cluster_size"] > 1].sort_values(["cluster_size", "group"], ascending=[False, True])
    if len(dup_df) >= 2:
        fig, axes = plt.subplots(2, 4, figsize=(10, 5), dpi=180)
        shown = []
        for g, gdf in dup_df.groupby("group", sort=False):
            if len(shown) >= 8:
                break
            shown.extend(list(gdf.head(2).itertuples()))
        for ax, r in zip(axes.flatten(), shown[:8]):
            ax.imshow(Image.open(r.cache_path))
            ax.set_title(f"{r.label}\n{r.group} (n={r.cluster_size})", fontsize=7.5)
            ax.axis("off")
        for ax in axes.flatten()[len(shown[:8]):]:
            ax.axis("off")
        fig.suptitle(f"Detected Burst/Duplicate Clusters (dhash<=4 or ResNet50 cos>={used_cos:.3f})", fontsize=9.5, fontweight="bold")
        fig.tight_layout(); fig.savefig(WORK / "k2_dup_clusters.png", dpi=180); plt.close(fig)

    print("\n=== [3] Running 5-Pretrained-Model Benchmark (3 seeds each) + Ablations ===")
    all_runs = []
    ARCHS = [
        "mobilenetv2_100",
        "efficientnet_b0",
        "resnet50",
        "convnext_tiny",
        "swin_tiny_patch4_window7_224",
    ]
    # 1. Core 5 pretrained architectures x 3 seeds on Cleaned Group-Split
    for arch in ARCHS:
        for seed in [0, 1, 2]:
            save_ck = (seed == 0)
            tag = f"{arch}__clean__pre__ce__s{seed}"
            all_runs.append(train_one(tag, arch, True, "ce", tr_c, va_c, te_c, seed=seed, epochs=15, bs=32, save_ckpt=save_ck))

    # 2. Scratch vs ImageNet ablation (mobilenetv2_100 & resnet50 scratch, 3 seeds)
    for arch in ["mobilenetv2_100", "resnet50"]:
        for seed in [0, 1, 2]:
            tag = f"{arch}__clean__scratch__ce__s{seed}"
            all_runs.append(train_one(tag, arch, False, "ce", tr_c, va_c, te_c, seed=seed, epochs=20, bs=32, save_ckpt=False))

    # 3. Class-imbalance ablation (wce + focal on convnext_tiny and mobilenetv2_100, 3 seeds)
    for arch in ["mobilenetv2_100", "convnext_tiny"]:
        for loss_nm in ["wce", "focal"]:
            for seed in [0, 1, 2]:
                tag = f"{arch}__clean__pre__{loss_nm}__s{seed}"
                all_runs.append(train_one(tag, arch, True, loss_nm, tr_c, va_c, te_c, seed=seed, epochs=15, bs=32, save_ckpt=False))

    # 4. Naive Random Split vs Cleaned Group-Split (on mobilenetv2_100 & convnext_tiny, 3 seeds)
    for arch in ["mobilenetv2_100", "convnext_tiny"]:
        for seed in [0, 1, 2]:
            tag = f"{arch}__naive_rand__pre__ce__s{seed}"
            all_runs.append(train_one(tag, arch, True, "ce", tr_n, va_n, te_n, seed=seed, epochs=15, bs=32, save_ckpt=False))

    # Aggregate results
    df_res = pd.DataFrame([{
        "tag": r["tag"], "arch": r["arch"], "pretrain": r["pretrain"], "loss": r["loss"],
        "split": "naive_rand" if "__naive_rand__" in r["tag"] else "clean_group",
        "seed": r["seed"], "params_m": r["params_m"],
        "acc": r["test_acc"], "bacc": r["test_bacc"], "macro_f1": r["test_macro_f1"],
        "auc_ovr": r["test_auc_ovr"], "ece": r["test_ece"], "ece_T": r["test_ece_T"],
        "border_acc": r["border_only_acc"], "center_acc": r["center_only_acc"],
        "onnx_mb": r["onnx_mb"], "onnx_cpu_ms": r["onnx_cpu_ms"], "wall_sec": r["wall_sec"],
    } for r in all_runs])
    df_res.to_csv(WORK / "k2_all_runs.csv", index=False)

    grp = df_res.groupby(["split", "arch", "pretrain", "loss"], as_index=False).agg(
        seeds=("seed", "count"),
        params_m=("params_m", "first"),
        acc_mean=("acc", "mean"), acc_std=("acc", "std"),
        f1_mean=("macro_f1", "mean"), f1_std=("macro_f1", "std"),
        bacc_mean=("bacc", "mean"), auc_mean=("auc_ovr", "mean"),
        ece_mean=("ece", "mean"), ece_T_mean=("ece_T", "mean"),
        border_mean=("border_acc", "mean"), center_mean=("center_acc", "mean"),
        onnx_mb=("onnx_mb", "first"), onnx_ms=("onnx_cpu_ms", "first"),
    )
    grp.to_csv(WORK / "k2_summary_table.csv", index=False)
    print("\n=== [4] AGGREGATED BENCHMARK SUMMARY ===")
    print(grp.round(4).to_string(index=False))

    # Plot 1: 5-Architecture Confusion Matrices (seed 0 cleaned CE)
    fig, axes = plt.subplots(1, 5, figsize=(18.5, 3.8), dpi=200)
    short_names = ["MobileNetV2", "EfficientNet-B0", "ResNet50", "ConvNeXt-Tiny", "Swin-Tiny"]
    for ax, arch, sname in zip(axes, ARCHS, short_names):
        r0 = [r for r in all_runs if r["tag"] == f"{arch}__clean__pre__ce__s0"][0]
        cm = np.array(r0["cm"], dtype=float)
        cm_norm = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1.0)
        ax.imshow(cm_norm, cmap="Blues", vmin=0, vmax=1)
        ax.set_title(f"{sname}\nAcc={r0['test_acc']*100:.1f}% | F1={r0['test_macro_f1']*100:.1f}%", fontsize=9, fontweight="bold")
        ax.set_xticks(range(5)); ax.set_yticks(range(5))
        ax.set_xticklabels(["ELS", "HLT", "LLS", "NUT", "RST"], fontsize=7.5)
        ax.set_yticklabels(["ELS", "HLT", "LLS", "NUT", "RST"] if ax is axes[0] else [], fontsize=7.5)
        for i in range(5):
            for j in range(5):
                val = cm[i, j]
                pct = cm_norm[i, j] * 100
                ax.text(j, i, f"{int(val)}\n({pct:.0f}%)", ha="center", va="center",
                        fontsize=6.5, color="white" if cm_norm[i, j] > 0.55 else "black")
        if ax is axes[0]:
            ax.set_ylabel("True Class", fontsize=8)
        ax.set_xlabel("Predicted", fontsize=8)
    fig.suptitle("Cleaned Groundnut Raw_Data (N=438 test) Confusion Matrices Across 5 Pretrained Models (Seed 0)", fontsize=11, fontweight="bold")
    fig.tight_layout()
    fig.savefig(WORK / "k2_cm_5models.png", dpi=200)
    plt.close(fig)

    # Plot 2: Training curves + Model Comparison Bar + Calibration
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.2), dpi=200)
    sub_main = grp[(grp["split"] == "clean_group") & (grp["pretrain"] == True) & (grp["loss"] == "ce")].copy()
    sub_main["order"] = sub_main["arch"].apply(lambda a: ARCHS.index(a))
    sub_main = sub_main.sort_values("order")
    x = np.arange(len(sub_main))
    ax1.bar(x - 0.17, sub_main["acc_mean"] * 100, 0.34, yerr=sub_main["acc_std"] * 100, capsize=3, label="Accuracy (%)", color="#1F4E78")
    ax1.bar(x + 0.17, sub_main["f1_mean"] * 100, 0.34, yerr=sub_main["f1_std"] * 100, capsize=3, label="Macro-F1 (%)", color="#2E7D32")
    ax1.set_xticks(x); ax1.set_xticklabels(short_names, fontsize=8, rotation=12)
    ax1.set_ylim(50, 102); ax1.set_ylabel("Score (%)", fontsize=9); ax1.grid(axis="y", ls="--", alpha=0.4)
    ax1.set_title("(a) 5-Architecture Performance (3-Seed Mean +/- Std)", fontsize=9.5, fontweight="bold")
    ax1.legend(fontsize=8)

    for arch, sname in zip(ARCHS, short_names):
        r0 = [r for r in all_runs if r["tag"] == f"{arch}__clean__pre__ce__s0"][0]
        eps = [h["epoch"] for h in r0["hist"]]
        vf1 = [h["val_f1"] * 100 for h in r0["hist"]]
        ax2.plot(eps, vf1, marker="o", ms=3, label=sname)
    ax2.set_xlabel("Epoch", fontsize=9); ax2.set_ylabel("Val Macro-F1 (%)", fontsize=9)
    ax2.set_title("(b) Validation Convergence Curves (Seed 0)", fontsize=9.5, fontweight="bold")
    ax2.grid(True, ls="--", alpha=0.4); ax2.legend(fontsize=7.5)
    fig.tight_layout()
    fig.savefig(WORK / "k2_model_comparison.png", dpi=200)
    plt.close(fig)

    # Grad-CAM on best architecture among the 4 CNN/ConvNet models
    cnn_sub = sub_main[sub_main["arch"] != "swin_tiny_patch4_window7_224"].sort_values("f1_mean", ascending=False)
    best_cnn_arch = str(cnn_sub.iloc[0]["arch"])
    best_ckpt = CKPT_DIR / f"{best_cnn_arch}__clean__pre__ce__s0.pt"
    if best_ckpt.exists():
        try:
            generate_gradcam(te_c, best_cnn_arch, best_ckpt, WORK / "k2_gradcam.png")
        except Exception as ge:
            print("Grad-CAM warn:", ge)

    # Save compact full-run json (including confusion matrices & per-class metrics)
    json.dump(all_runs, open(WORK / "k2_all_runs_full.json", "w"), indent=1)

    meta_out = {
        "raw_total": int(len(df)),
        "unique_groups": int(df["group"].nunique()),
        "dup_cluster_imgs": n_dup_imgs,
        "cos_thr_used": used_cos,
        "naive_split_leaked_cluster_imgs": n_leaked_naive,
        "best_cnn_gradcam": best_cnn_arch,
        "total_runs": len(all_runs),
        "total_elapsed_sec": round(time.time() - t_all, 1),
    }
    json.dump(meta_out, open(WORK / "k2_meta.json", "w"), indent=2)
    print("\n=== K2 BENCHMARK COMPLETE ===", meta_out)

if __name__ == "__main__":
    try:
        run()
    except Exception:
        tb = traceback.format_exc()
        print("FATAL ERROR:\n", tb)
        with open(WORK / "k2_traceback.txt", "w") as f:
            f.write(tb)
        raise
