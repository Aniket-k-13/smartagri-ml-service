#!/usr/bin/env python
"""
pdbench - plant-disease generalization benchmark harness (single file, Kaggle-friendly).

Pipeline (one command each):
  tree   print a compact folder tree (paste the output to the chat)
  add    index one dataset -> resize (cached) -> perceptual hash -> near-dup groups ->
         fixed group-aware 70/15/15 split -> WORK/data/<name>.csv
  train  train/eval one config (arch, pretrain, loss, aug, seed, train sets, eval sets)
  report aggregate runs/*/results.json into mean +/- std tables

Design rules
  * Splits are made ONCE per dataset (seed 0, group-aware) and never change. Training seeds
    only change init / data order / augmentation.
  * Model selection uses the ID val split of the TRAIN sets only. Never the target set.
  * Cross-dataset eval: each eval set is scored on the label space
    (labels present in that set) AND (labels the model was trained on). Logits outside that space
    are masked. Rows whose label the model never saw are NOT scored in acc/F1; their logits are
    saved separately (ood_*) for unseen-disease / reject experiments.
  * Logits of every eval set are saved -> calibration, temperature scaling, reject curves can be
    done offline without retraining.

Env: PDB_WORK (default /kaggle/working/pdb). Internet must be ON for pretrained weights.
"""
import argparse, json, os, re, sys, time, math, random, shutil
from pathlib import Path
import numpy as np
import pandas as pd

WORK = Path(os.environ.get("PDB_WORK", "/kaggle/working/pdb"))
IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


# =============================================================================================
# 0. taxonomy  (crop x disease). Unmapped names are kept as-is (normalized) => they simply
#    won't be shared across datasets. `add` prints the label table so we can fix aliases.
# =============================================================================================
def norm(s):
    return re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")


CROP_ALIAS = {
    "corn_maize": "maize", "corn": "maize", "maize": "maize",
    "pepper_bell": "pepper", "bell_pepper": "pepper", "pepper": "pepper",
    "chili": "chilli", "chilli": "chilli", "chili_pepper": "chilli",
    "peanut": "groundnut", "groundnut": "groundnut",
    "soybean": "soybean", "soy": "soybean",
}
DISEASE_ALIAS = {
    "healthy": "healthy", "healthy_leaf": "healthy", "normal": "healthy",
    "apple_scab": "scab", "scab": "scab",
    "cedar_apple_rust": "rust", "rust": "rust",
    "cercospora_leaf_spot_gray_leaf_spot": "gray_leaf_spot", "gray_leaf_spot": "gray_leaf_spot",
    "corn_gray_leaf_spot": "gray_leaf_spot",
    "northern_leaf_blight": "northern_leaf_blight", "nlb": "northern_leaf_blight",
    "corn_leaf_blight": "northern_leaf_blight",  # PlantDoc name; VERIFY it really means NLB
    "common_rust": "common_rust", "corn_rust": "common_rust",  # PlantDoc name; verify
    "maize_lethal_necrosis": "mln", "mln": "mln",
    "maize_streak_virus": "msv", "msv": "msv",
}


def unify(crop_raw, disease_raw):
    c = norm(crop_raw) if crop_raw is not None else "unknown"
    c = CROP_ALIAS.get(c, c)
    d = norm(disease_raw)
    # strip a leading crop name ("tomato_early_blight" stays; "apple_scab" is aliased above)
    d = DISEASE_ALIAS.get(d, d)
    return c, d


# =============================================================================================
# 1. indexers: return DataFrame[src, crop_raw, disease_raw]
# =============================================================================================
def _walk_imgs(root):
    out = []
    for dp, _, fn in os.walk(root):
        for f in fn:
            if Path(f).suffix.lower() in IMG_EXT:
                out.append(os.path.join(dp, f))
    return out


def idx_folder(root, crop=None, sep=None, skip=()):
    """class = parent folder name. If sep given (PlantVillage '___'), crop is split off the folder name."""
    skip = {s.lower() for s in skip}
    rows = []
    for p in _walk_imgs(root):
        parts = [x.lower() for x in Path(p).parts]
        if skip & set(parts):
            continue
        cls = Path(p).parent.name
        if sep and sep in cls:
            c, d = cls.split(sep, 1)
        else:
            c, d = crop, cls
        rows.append((p, c, d))
    return pd.DataFrame(rows, columns=["src", "crop_raw", "disease_raw"])


def idx_pv(root, **_):
    """Kaggle abdallahalidev/plantvillage-dataset: use ONLY the 'color' folder."""
    cands = []
    for dp, dn, _ in os.walk(root):
        for d in dn:
            if d.lower() == "color":
                cands.append(os.path.join(dp, d))
    assert cands, "no 'color' dir under root - run `tree` and paste it"
    cands.sort(key=len)
    print("PlantVillage color dir:", cands[0])
    return idx_folder(cands[0], sep="___")


def idx_pp21(root, **_):
    """Plant Pathology 2021: train.csv (image, labels) + train_images/. Single-label rows only."""
    csvs = []
    for dp, _, fn in os.walk(root):
        for f in fn:
            if f.lower() == "train.csv":
                csvs.append(os.path.join(dp, f))
    assert csvs, "train.csv not found - run `tree`"
    csv = sorted(csvs, key=len)[0]
    base = Path(csv).parent
    t = pd.read_csv(csv)
    imgdir = None
    for dp, dn, _ in os.walk(base):
        if "train_images" in dn:
            imgdir = Path(dp) / "train_images"
            break
    assert imgdir is not None, "train_images/ not found - run `tree`"
    n0 = len(t)
    t = t[~t["labels"].str.contains(" ")]  # drop multi-label
    print(f"PP2021: {n0} rows, kept single-label {len(t)} ({len(t)/n0:.1%}); dropped multi-label rest")
    rows = [(str(imgdir / r.image), "apple", r.labels) for r in t.itertuples()]
    return pd.DataFrame(rows, columns=["src", "crop_raw", "disease_raw"])


INDEXERS = {"folder": idx_folder, "pv": idx_pv, "pp21": idx_pp21}


# =============================================================================================
# 2. prep: resize (short side 256, cached) + 64-bit dhash + original size/filesize
# =============================================================================================
def _prep_one(t):
    from PIL import Image, ImageOps
    i, src, dst, size = t
    try:
        w0 = h0 = -1
        if os.path.exists(dst):
            im = Image.open(dst).convert("RGB")
        else:
            im = Image.open(src)
            w0, h0 = im.size
            try:
                im.draft("RGB", (size * 2, size * 2))  # fast downscale for huge jpegs
            except Exception:
                pass
            im = ImageOps.exif_transpose(im).convert("RGB")
            w, h = im.size
            s = size / min(w, h)
            if s < 1:
                im = im.resize((max(size, round(w * s)), max(size, round(h * s))), Image.BICUBIC)
            im.save(dst, quality=92)
        g = np.asarray(im.convert("L").resize((9, 8), Image.BILINEAR), dtype=np.int16)
        bits = (g[:, 1:] > g[:, :-1]).flatten()
        hx = np.packbits(bits).tobytes().hex()
        return i, True, hx, w0, h0, os.path.getsize(src)
    except Exception as e:  # corrupt / unreadable file
        return i, False, "0" * 16, -1, -1, -1


POP8 = np.array([bin(i).count("1") for i in range(256)], dtype=np.uint8)


def dedup_groups(hexes, thr=3, maxbucket=1500):
    """Near-duplicate groups via 4-band multi-index hashing on 64-bit dhash.
    Pigeonhole: Hamming<=3 => at least one 16-bit band identical => guaranteed candidate.
    Catches re-saves/rescales/small crops. Does NOT catch rotated/flipped copies or same-leaf
    different-shot images (use embedding clustering later)."""
    n = len(hexes)
    h = np.array([int(x, 16) for x in hexes], dtype=np.uint64)
    parent = np.arange(n)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    skipped = 0
    for b in range(4):
        band = (h >> np.uint64(16 * b)) & np.uint64(0xFFFF)
        order = np.argsort(band, kind="stable")
        sb = band[order]
        cuts = np.flatnonzero(np.diff(sb)) + 1
        for grp in np.split(order, cuts):
            if len(grp) < 2:
                continue
            if len(grp) > maxbucket:
                skipped += len(grp)
                continue
            x = (h[grp][:, None] ^ h[grp][None, :]).astype(np.uint64)
            d = POP8[x.view(np.uint8).reshape(len(grp), len(grp), 8)].sum(-1)
            ii, jj = np.nonzero(np.triu(d <= thr, 1))
            for a, c in zip(ii, jj):
                ra, rc = find(grp[a]), find(grp[c])
                if ra != rc:
                    parent[ra] = rc
    if skipped:
        print(f"  [warn] {skipped} image-slots in oversized hash buckets skipped (blank/uniform images?)")
    return np.array([find(i) for i in range(n)])


def make_split(df, n=7, seed=0):
    from sklearn.model_selection import StratifiedGroupKFold
    sg = StratifiedGroupKFold(n_splits=n, shuffle=True, random_state=seed)
    fold = np.full(len(df), -1)
    for k, (_, te) in enumerate(sg.split(df, df["label"], df["group"])):
        fold[te] = k
    return np.where(fold == 0, "test", np.where(fold == 1, "val", "train"))


def cmd_add(a):
    from multiprocessing import Pool
    from tqdm.auto import tqdm
    (WORK / "data").mkdir(parents=True, exist_ok=True)
    imgdir = WORK / "img" / a.name
    imgdir.mkdir(parents=True, exist_ok=True)
    fn = INDEXERS[a.kind]
    df = fn(a.root, crop=a.crop, sep=a.sep, skip=tuple(a.skip)) if a.kind == "folder" else fn(a.root)
    assert len(df), "indexer found 0 images"
    if a.crop and df["crop_raw"].isna().all():
        df["crop_raw"] = a.crop
    df["dataset"] = a.name
    cu = [unify(c, d) for c, d in zip(df.crop_raw, df.disease_raw)]
    df["crop"] = [c for c, _ in cu]
    df["disease"] = [d for _, d in cu]
    df["label"] = df["crop"] + "__" + df["disease"]
    df["binary"] = np.where(df["disease"] == "healthy", "healthy", "diseased")
    df["rpath"] = [str(imgdir / f"{i:06d}.jpg") for i in range(len(df))]
    for k in ("setting", "background", "country", "license"):
        df[k] = getattr(a, k)
    print(f"{a.name}: {len(df)} images found. resizing (short side {a.size}) + hashing ...")
    tasks = [(i, s, d, a.size) for i, (s, d) in enumerate(zip(df.src, df.rpath))]
    res = [None] * len(df)
    with Pool(a.workers) as p:
        for r in tqdm(p.imap_unordered(_prep_one, tasks, chunksize=32), total=len(tasks)):
            res[r[0]] = r
    ok = np.array([r[1] for r in res])
    df["hash"] = [r[2] for r in res]
    df["w0"] = [r[3] for r in res]
    df["h0"] = [r[4] for r in res]
    df["fsize"] = [r[5] for r in res]
    print(f"  unreadable/corrupt dropped: {(~ok).sum()}")
    df = df[ok].reset_index(drop=True)
    g = dedup_groups(df["hash"].tolist(), thr=a.dup_thr)
    df["group"] = [f"{a.name}_{x}" for x in g]
    gs = df.groupby("group")["group"].transform("size")
    dup_frac = float((gs > 1).mean())
    df["split"] = make_split(df, seed=0)
    df.to_csv(WORK / "data" / f"{a.name}.csv", index=False)
    info = dict(name=a.name, n=len(df), n_groups=int(df["group"].nunique()), dup_frac=dup_frac,
                dup_thr=a.dup_thr, size=a.size)
    json.dump(info, open(WORK / "data" / f"{a.name}.info.json", "w"), indent=1)
    print(f"\n== {a.name}: {len(df)} imgs, {info['n_groups']} near-dup groups, "
          f"{dup_frac:.1%} of images have a near-duplicate (dhash<= {a.dup_thr}) ==")
    print(df.groupby(["crop", "label"]).size().rename("n").to_frame().join(
        pd.crosstab(df["label"], df["split"])).to_string())
    print("\nraw -> unified label map (check aliases!):")
    print(df.groupby(["crop_raw", "disease_raw", "label"]).size().rename("n").to_string())
    print("\nRepeat dedup is a LOWER bound on leakage. Saved:", WORK / "data" / f"{a.name}.csv")


def cmd_tree(a):
    root = Path(a.root)
    tot = sum(1 for _, _, fs in os.walk(root) for f in fs if Path(f).suffix.lower() in IMG_EXT)
    print(f"{root}  (total images recursive: {tot})")

    def walk(p, depth, ind):
        try:
            items = sorted(p.iterdir(), key=lambda x: x.name)
        except Exception:
            return
        dirs = [x for x in items if x.is_dir()]
        files = [x for x in items if x.is_file()]
        imgs = [f for f in files if f.suffix.lower() in IMG_EXT]
        other = [f.name for f in files if f.suffix.lower() not in IMG_EXT]
        ex = f"  other files: {other[:6]}" if other else ""
        print(f"{ind}{p.name}/  [{len(imgs)} imgs, {len(dirs)} dirs]{ex}")
        if depth == 0:
            return
        for d in dirs[: a.maxdirs]:
            walk(d, depth - 1, ind + "  ")
        if len(dirs) > a.maxdirs:
            print(f"{ind}  ... +{len(dirs) - a.maxdirs} more dirs")

    walk(root, a.depth, "")


# =============================================================================================
# 3. metrics
# =============================================================================================
def softmax(z):
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def masked(logits, space):
    out = np.full_like(logits, -1e9, dtype=np.float32)
    out[:, space] = logits[:, space]
    return out


def ece_score(p, y, bins=15):
    conf, pred = p.max(1), p.argmax(1)
    acc = (pred == y).astype(float)
    e = 0.0
    edges = np.linspace(0, 1, bins + 1)
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            e += m.mean() * abs(acc[m].mean() - conf[m].mean())
    return float(e)


def fit_temp(logits, y):
    import torch
    lg = torch.tensor(logits, dtype=torch.float32)
    yy = torch.tensor(y)
    logT = torch.zeros(1, requires_grad=True)
    opt = torch.optim.LBFGS([logT], lr=0.1, max_iter=100)

    def closure():
        opt.zero_grad()
        l = torch.nn.functional.cross_entropy(lg / logT.exp(), yy)
        l.backward()
        return l

    opt.step(closure)
    return float(logT.exp().clamp(0.05, 20).item())


def metrics(logits, y, space, classes, T=1.0):
    from sklearn.metrics import f1_score, balanced_accuracy_score
    lg = masked(logits, space) / T
    p = softmax(lg)
    pred = p.argmax(1)
    labs = np.unique(y)
    rec = {classes[c]: float((pred[y == c] == c).mean()) for c in labs}
    return dict(
        n=int(len(y)), acc=float((pred == y).mean()),
        f1=float(f1_score(y, pred, labels=labs, average="macro", zero_division=0)),
        bacc=float(balanced_accuracy_score(y, pred)),
        ece=ece_score(p, y), nll=float(-np.log(p[np.arange(len(y)), y] + 1e-12).mean()),
        conf=float(p.max(1).mean()), recall=rec)


# =============================================================================================
# 4. train / eval
# =============================================================================================
TRANSFORMERISH = ("vit", "deit", "swin", "convnext", "dinov2", "clip", "siglip", "eva", "beit")


def load_sets(names, crops):
    dfs = []
    for n in names:
        f = WORK / "data" / f"{n}.csv"
        assert f.exists(), f"{f} missing - run `add` for {n}"
        d = pd.read_csv(f)
        d["ridx"] = np.arange(len(d))
        if crops:
            d = d[d["crop"].isin(crops)]
        dfs.append(d)
    return pd.concat(dfs, ignore_index=True)


def cmd_train(a):
    import torch, torch.nn as nn, torch.nn.functional as F, timm
    from torch.utils.data import Dataset, DataLoader
    from torchvision import transforms as T
    from PIL import Image
    from timm.data import Mixup
    from timm.loss import SoftTargetCrossEntropy

    tag = a.tag or "{arch}__{train}__{crops}__{pre}__{loss}__{aug}__{mode}__t{target}__s{seed}".format(
        arch=a.arch.replace("/", "-"), train="+".join(a.train_sets), crops="+".join(a.crops) or "all",
        pre=a.pretrain, loss=a.loss, aug=a.aug, mode=a.mode, target=a.target, seed=a.seed)
    out = WORK / "runs" / tag
    if (out / "results.json").exists() and not a.force:
        print("SKIP (done):", tag)
        return
    out.mkdir(parents=True, exist_ok=True)

    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed); torch.cuda.manual_seed_all(a.seed)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    amp = dev == "cuda"
    t_start = time.time()

    # ---- data
    full = load_sets(a.train_sets, a.crops)
    tr = full[full["split"] == "train"]
    va = full[full["split"] == "val"]
    if a.limit:
        tr = tr.sample(min(len(tr), a.limit), random_state=0)
        va = va.sample(min(len(va), a.limit), random_state=0)
    tg = a.target
    classes = sorted(tr[tg].unique())
    c2i = {c: i for i, c in enumerate(classes)}
    K = len(classes)
    va = va[va[tg].isin(c2i)]
    print(f"[{tag}] K={K} train={len(tr)} val={len(va)} device={dev}")
    cnt = tr[tg].value_counts().reindex(classes).values.astype(float)

    # ---- model
    kw = {}
    if any(k in a.arch for k in ("vit", "deit", "dinov2", "swin", "eva")):
        kw["img_size"] = a.img_size
    pre = a.pretrain in ("imagenet", "default")
    ncls = 0 if a.mode == "linear" else K
    try:
        model = timm.create_model(a.arch, pretrained=pre, num_classes=ncls, **kw)
    except TypeError:
        model = timm.create_model(a.arch, pretrained=pre, num_classes=ncls)
    if a.pretrain == "ckpt":
        sd = torch.load(a.ckpt, map_location="cpu")
        msd = model.state_dict()
        sd = {k: v for k, v in sd.items() if k in msd and v.shape == msd[k].shape}
        print("ckpt: loaded", len(sd), "/", len(msd), "tensors")
        model.load_state_dict(sd, strict=False)
    if a.mode == "linear":
        assert a.pretrain != "scratch", "linear probe on random weights is meaningless"
    model = model.to(dev).to(memory_format=torch.channels_last)
    cfg = timm.data.resolve_data_config({}, model=model)
    mean, std = cfg["mean"], cfg["std"]
    params_m = sum(p.numel() for p in model.parameters()) / 1e6
    size = a.img_size
    BIC = T.InterpolationMode.BICUBIC
    nrm = T.Normalize(mean, std)
    tf_ev = T.Compose([T.Resize(int(size * 256 / 224), interpolation=BIC), T.CenterCrop(size), T.ToTensor(), nrm])
    base = [T.RandomResizedCrop(size, scale=(0.4, 1.0), interpolation=BIC), T.RandomHorizontalFlip(),
            T.RandomVerticalFlip(0.2)]
    mid = [T.RandAugment(2, 9)] if a.aug == "randaug" else [T.RandomRotation(20), T.ColorJitter(0.3, 0.3, 0.2, 0.02)]
    tf_tr = T.Compose(base + mid + [T.ToTensor(), nrm])

    class DS(Dataset):
        def __init__(s, paths, y, tf):
            s.p, s.y, s.tf = list(paths), y, tf

        def __len__(s):
            return len(s.p)

        def __getitem__(s, i):
            return s.tf(Image.open(s.p[i]).convert("RGB")), int(s.y[i])

    def loader(df, tf, shuffle, y=None):
        y = np.zeros(len(df), dtype=int) if y is None else y
        return DataLoader(DS(df["rpath"], y, tf), batch_size=a.bs, shuffle=shuffle, drop_last=shuffle,
                          num_workers=a.workers, pin_memory=amp, persistent_workers=a.workers > 0)

    @torch.no_grad()
    def raw_forward(df, tf):
        model.eval()
        outs = []
        for x, _ in loader(df, tf, False):
            x = x.to(dev, non_blocking=True).to(memory_format=torch.channels_last)
            with torch.autocast("cuda", dtype=torch.float16, enabled=amp):
                outs.append(model(x).float().cpu())
        return torch.cat(outs).numpy() if outs else np.zeros((0, 1), np.float32)

    # ---- loss
    wts = None
    if a.loss == "wce":
        wts = torch.tensor(cnt.sum() / (K * cnt), dtype=torch.float32, device=dev)

    def crit(x, y):
        if a.loss == "focal":
            lp = F.log_softmax(x.float(), 1)
            lpt = lp.gather(1, y[:, None])[:, 0]
            return (-(1 - lpt.exp()) ** a.gamma * lpt).mean()
        return F.cross_entropy(x.float(), y, weight=wts, label_smoothing=a.ls)

    space_va = np.array([c2i[c] for c in sorted(va[tg].unique())])
    yva = va[tg].map(c2i).values

    hist = []
    train_time = 0.0
    seen = 0
    if a.mode == "finetune":
        # ---- optimizer
        lr = a.lr or (1e-3 if a.pretrain == "scratch" else (1e-4 if any(k in a.arch for k in TRANSFORMERISH) else 3e-4))
        head = list(model.get_classifier().parameters())
        hid = {id(p) for p in head}
        body = [p for p in model.parameters() if id(p) not in hid]
        hm = 1.0 if a.pretrain == "scratch" else 10.0
        opt = torch.optim.AdamW([{"params": body, "lr": lr}, {"params": head, "lr": lr * hm}], weight_decay=a.wd)
        ytr = tr[tg].map(c2i).values
        tl = loader(tr, tf_tr, True, ytr)
        steps = a.epochs * len(tl)
        warm = max(1, len(tl))

        def lam(s):
            return (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, steps - warm)))

        sched = torch.optim.lr_scheduler.LambdaLR(opt, lam)
        scaler = torch.amp.GradScaler("cuda", enabled=amp)
        mix = None
        if a.aug in ("mixup", "cutmix"):
            mix = Mixup(mixup_alpha=0.2 if a.aug == "mixup" else 0.0, cutmix_alpha=1.0 if a.aug == "cutmix" else 0.0,
                        prob=1.0, switch_prob=0.5, mode="batch", label_smoothing=a.ls, num_classes=K)
            soft = SoftTargetCrossEntropy()
        best, best_f1, bad = None, -1, 0
        for ep in range(a.epochs):
            model.train()
            t0 = time.time()
            tl_loss = 0.0
            for x, y in tl:
                x = x.to(dev, non_blocking=True).to(memory_format=torch.channels_last)
                y = y.to(dev, non_blocking=True)
                if mix:
                    x, ys = mix(x, y)
                with torch.autocast("cuda", dtype=torch.float16, enabled=amp):
                    o = model(x)
                loss = soft(o.float(), ys) if mix else crit(o, y)
                opt.zero_grad(set_to_none=True)
                scaler.scale(loss).backward()
                scaler.unscale_(opt)
                nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                scaler.step(opt); scaler.update(); sched.step()
                tl_loss += loss.item()
                seen += len(x)
            train_time += time.time() - t0
            m = metrics(raw_forward(va, tf_ev), yva, space_va, classes)
            hist.append(dict(epoch=ep + 1, loss=tl_loss / len(tl), val_acc=m["acc"], val_f1=m["f1"],
                             val_ece=m["ece"], sec=time.time() - t0))
            print(f"  ep{ep+1:02d} loss {hist[-1]['loss']:.4f} val acc {m['acc']:.4f} f1 {m['f1']:.4f} "
                  f"({hist[-1]['sec']:.0f}s)")
            if m["f1"] > best_f1:
                best_f1, bad = m["f1"], 0
                best = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
            else:
                bad += 1
                if a.patience and bad >= a.patience:
                    print("  early stop"); break
        model.load_state_dict(best)
        if a.save_ckpt:
            torch.save(best, out / "model.pt")
        get_logits = lambda df: raw_forward(df, tf_ev)
    else:
        # ---- linear probe on cached frozen features
        feats = {}

        @torch.no_grad()
        def dataset_feats(name):
            f = WORK / "feats" / f"{a.arch.replace('/', '-')}__{a.img_size}__{name}.npy"
            if f.exists():
                return np.load(f)
            f.parent.mkdir(parents=True, exist_ok=True)
            d = pd.read_csv(WORK / "data" / f"{name}.csv")
            if a.limit:
                d = d.iloc[: a.limit]
            print(f"  extracting features {name} ({len(d)}) ...")
            t0 = time.time()
            x = raw_forward(d, tf_ev)
            nonlocal train_time
            train_time += time.time() - t0
            if not a.limit:
                np.save(f, x.astype(np.float16))
            return x.astype(np.float16)

        def featmat(df):
            out_ = None
            for n in df["dataset"].unique():
                if n not in feats:
                    feats[n] = dataset_feats(n)
                pos = np.flatnonzero((df["dataset"] == n).values)
                ridx = df["ridx"].values[pos]
                if a.limit:
                    ridx = np.minimum(ridx, len(feats[n]) - 1)
                if out_ is None:
                    out_ = np.zeros((len(df), feats[n].shape[1]), np.float32)
                out_[pos] = feats[n][ridx]
            return out_

        Xtr, Xva = featmat(tr), featmat(va)
        mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-6
        Xt = torch.tensor((Xtr - mu) / sd, device=dev)
        Xv = torch.tensor((Xva - mu) / sd, device=dev)
        yt = torch.tensor(tr[tg].map(c2i).values, device=dev)
        best, best_f1 = None, -1
        for wd in (1e-4, 1e-3, 1e-2):
            torch.manual_seed(a.seed)
            W = nn.Linear(Xt.shape[1], K).to(dev)
            o2 = torch.optim.AdamW(W.parameters(), lr=3e-3, weight_decay=wd)
            for s in range(a.lp_steps):
                for g in o2.param_groups:
                    g["lr"] = 3e-3 * 0.5 * (1 + math.cos(math.pi * s / a.lp_steps))
                l = crit(W(Xt), yt)
                o2.zero_grad(); l.backward(); o2.step()
            with torch.no_grad():
                m = metrics(W(Xv).cpu().numpy(), yva, space_va, classes)
            hist.append(dict(wd=wd, val_acc=m["acc"], val_f1=m["f1"]))
            print(f"  wd {wd}: val acc {m['acc']:.4f} f1 {m['f1']:.4f}")
            if m["f1"] > best_f1:
                best_f1, best = m["f1"], W
        W = best

        def get_logits(df):
            with torch.no_grad():
                return W(torch.tensor((featmat(df) - mu) / sd, device=dev)).cpu().numpy()

    # ---- temperature (fit on ID val only) + evaluation of every set
    lg_va = masked(get_logits(va), space_va)
    Tm = fit_temp(lg_va, yva)
    print(f"  temperature (val) = {Tm:.3f}")
    evals = {}
    names = list(dict.fromkeys(list(a.train_sets) + list(a.eval_sets)))
    for n in names:
        d = load_sets([n], a.crops)
        d = d[d["split"] == "test"] if n in a.train_sets else d
        if a.limit:
            d = d.sample(min(len(d), a.limit), random_state=0)
        if not len(d):
            continue
        lab = sorted(set(d[tg]) & set(classes))
        keep = d[tg].isin(lab)
        dk, do = d[keep], d[~keep]
        if not len(dk):
            evals[n] = dict(n=0, note="no label overlap with training classes",
                            dropped_labels=sorted(set(d[tg])))
            print(f"  [{n}] NO overlap with train classes"); continue
        space = np.array([c2i[c] for c in lab])
        y = dk[tg].map(c2i).values
        lg = get_logits(dk)
        m = metrics(lg, y, space, classes)
        mT = metrics(lg, y, space, classes, T=Tm)
        m.update(ece_T=mT["ece"], nll_T=mT["nll"], T=Tm, n_dropped=int(len(do)),
                 dropped_labels=sorted(set(do[tg])), label_space=lab,
                 role="id" if n in a.train_sets else "cross", setting=str(d["setting"].iloc[0]))
        evals[n] = m
        lo = get_logits(do.iloc[:5000]) if len(do) else np.zeros((0, K), np.float32)
        np.savez_compressed(out / f"logits_{n}.npz", logits=lg.astype(np.float16), y=y, space=space,
                            path=dk["rpath"].values, classes=np.array(classes),
                            ood_logits=lo.astype(np.float16), ood_label=do[tg].values[:5000],
                            ood_path=do["rpath"].values[:5000])
        print(f"  [{n}] ({m['role']}) n={m['n']} acc {m['acc']:.4f} f1 {m['f1']:.4f} "
              f"ece {m['ece']:.3f}->{m['ece_T']:.3f}  unseen-label rows: {len(do)}")

    wall = time.time() - t_start
    res = dict(tag=tag, args={k: v for k, v in vars(a).items() if k != "f"}, classes=classes, params_m=params_m, n_train=int(len(tr)),
               n_val=int(len(va)), train_imgs_per_s=(seen / train_time if train_time and seen else None),
               train_sec=train_time, wall_sec=wall, gpu=(torch.cuda.get_device_name(0) if amp else "cpu"),
               peak_mem_gb=(torch.cuda.max_memory_allocated() / 1e9 if amp else 0), hist=hist, evals=evals,
               temperature=Tm)
    tmp = out / "results.json.tmp"  # atomic write: a crashed run never leaves a half-written results.json
    json.dump(res, open(tmp, "w"), indent=1, default=str)
    os.replace(tmp, out / "results.json")
    led = WORK / "runs" / "ledger.csv"
    pd.DataFrame([dict(tag=tag, wall_min=wall / 60, imgs_per_s=res["train_imgs_per_s"])]).to_csv(
        led, mode="a", header=not led.exists(), index=False)
    print(f"DONE {tag}  wall {wall/60:.1f} min")


# =============================================================================================
# 5. report
# =============================================================================================
def cmd_report(a):
    rows = []
    for f in (WORK / "runs").glob("*/results.json"):
        r = json.load(open(f))
        ar = r["args"]
        for n, e in r["evals"].items():
            if not e.get("n"):
                continue
            rows.append(dict(arch=ar["arch"], pre=ar["pretrain"], mode=ar["mode"], loss=ar["loss"], aug=ar["aug"],
                             train="+".join(ar["train_sets"]), crops="+".join(ar["crops"]) or "all",
                             target=ar["target"], eval=n, role=e["role"], seed=ar["seed"], acc=e["acc"], f1=e["f1"],
                             ece=e["ece"], ece_T=e["ece_T"], n=e["n"], n_dropped=e["n_dropped"],
                             wall_min=r["wall_sec"] / 60))
    df = pd.DataFrame(rows)
    if df.empty:
        print("no runs"); return
    g = df.groupby(["train", "crops", "arch", "pre", "mode", "loss", "aug", "target", "eval", "role"])
    t = g.agg(seeds=("seed", "nunique"), acc=("acc", "mean"), acc_sd=("acc", "std"), f1=("f1", "mean"),
              f1_sd=("f1", "std"), ece=("ece", "mean"), ece_T=("ece_T", "mean"), n=("n", "first")).reset_index()
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)
    print(t.round(4).to_string(index=False))
    t.to_csv(WORK / "report.csv", index=False)
    print(f"\nGPU-ish wall hours used so far: {df.drop_duplicates(['arch','train','seed','pre','loss','aug','mode','crops'])['wall_min'].sum()/60:.2f}")


def main():
    p = argparse.ArgumentParser()
    sp = p.add_subparsers(dest="cmd", required=True)
    t = sp.add_parser("tree"); t.add_argument("root"); t.add_argument("--depth", type=int, default=3)
    t.add_argument("--maxdirs", type=int, default=8); t.set_defaults(f=cmd_tree)

    d = sp.add_parser("add")
    d.add_argument("--name", required=True); d.add_argument("--kind", choices=list(INDEXERS), default="folder")
    d.add_argument("--root", required=True); d.add_argument("--crop", default=None)
    d.add_argument("--sep", default=None, help="split crop off folder name, e.g. '___'")
    d.add_argument("--skip", nargs="*", default=[], help="folder names to ignore (e.g. segmented grayscale)")
    d.add_argument("--setting", default="unknown", help="lab|field|web")
    d.add_argument("--background", default="unknown", help="uniform|complex|mixed")
    d.add_argument("--country", default="unknown"); d.add_argument("--license", default="verify")
    d.add_argument("--size", type=int, default=256); d.add_argument("--dup_thr", type=int, default=3)
    d.add_argument("--workers", type=int, default=os.cpu_count() or 4); d.set_defaults(f=cmd_add)

    r = sp.add_parser("train")
    r.add_argument("--arch", required=True, help="any timm name, e.g. mobilenetv2_100 efficientnet_b0 resnet50 "
                   "convnext_tiny vit_small_patch16_224 deit_small_patch16_224 swin_tiny_patch4_window7_224 "
                   "vit_small_patch14_dinov2.lvd142m vit_base_patch16_clip_224.openai")
    r.add_argument("--train_sets", nargs="+", required=True); r.add_argument("--eval_sets", nargs="*", default=[])
    r.add_argument("--crops", nargs="*", default=[]); r.add_argument("--target", choices=["label", "binary"], default="label")
    r.add_argument("--pretrain", choices=["scratch", "imagenet", "default", "ckpt"], default="imagenet")
    r.add_argument("--ckpt", default=None); r.add_argument("--save_ckpt", action="store_true")
    r.add_argument("--mode", choices=["finetune", "linear"], default="finetune")
    r.add_argument("--loss", choices=["ce", "wce", "focal"], default="ce"); r.add_argument("--gamma", type=float, default=2.0)
    r.add_argument("--aug", choices=["basic", "randaug", "mixup", "cutmix"], default="basic")
    r.add_argument("--seed", type=int, default=0); r.add_argument("--epochs", type=int, default=15)
    r.add_argument("--bs", type=int, default=64); r.add_argument("--lr", type=float, default=None)
    r.add_argument("--wd", type=float, default=0.05); r.add_argument("--ls", type=float, default=0.0)
    r.add_argument("--img_size", type=int, default=224); r.add_argument("--workers", type=int, default=4)
    r.add_argument("--patience", type=int, default=5); r.add_argument("--lp_steps", type=int, default=400)
    r.add_argument("--limit", type=int, default=0, help="debug: subsample rows"); r.add_argument("--force", action="store_true")
    r.add_argument("--tag", default=None); r.set_defaults(f=cmd_train)

    s = sp.add_parser("report"); s.set_defaults(f=cmd_report)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
