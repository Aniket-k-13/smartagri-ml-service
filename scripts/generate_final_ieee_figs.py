import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from PIL import Image

OUT = Path(r"c:\Users\anike\Desktop\EDI SEM-5\ieee_final_figs")
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman", "DejaVu Serif"]

k2_sum = pd.read_csv(r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\kaggle_outputs\k2\k2_summary_table.csv")
k2_runs = json.load(open(r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\kaggle_outputs\k2\k2_all_runs_full.json"))
k3_sum = pd.read_csv(r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\kaggle_outputs\k3\k3_summary.csv")

# ---------------------------------------------------------
# FIG A (1-col 3.45"): 5-Model Accuracy/F1 + Scratch/Focal + Leakage & Pareto
# ---------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(3.48, 4.35), dpi=300)

# Panel (a): 10k Pre-Split Leakage Collapse vs Raw_Data Scratch/Pretrained
cats = ["10k Leaky\nMobileNetV2", "10k Clean\nMobileNetV2", "10k Leaky\nResNet50", "10k Clean\nResNet50"]
vals, errs = [], []
for arch, reg in [("mobilenetv2_100", "official_leaky"), ("mobilenetv2_100", "clustered_clean"),
                  ("resnet50", "official_leaky"), ("resnet50", "clustered_clean")]:
    row = k3_sum[(k3_sum["arch"] == arch) & (k3_sum["regime"] == reg)].iloc[0]
    vals.append(row["acc_mean"] * 100); errs.append(row["acc_std"] * 100)
cols = ["#C0392B", "#1F4E78", "#C0392B", "#1F4E78"]
bars = ax1.bar(cats, vals, yerr=errs, capsize=3, color=cols, edgecolor="#222", lw=0.6, width=0.52)
ax1.set_title("(a) 10k Archive Pre-Split Leakage Inflation (3 Seeds)", fontsize=7.8, fontweight="bold", pad=5)
ax1.set_ylabel("Accuracy (%)", fontsize=7.5)
ax1.set_ylim(60, 108)
ax1.tick_params(axis="both", labelsize=6.5)
ax1.grid(axis="y", ls="--", alpha=0.4)
for b, e in zip(bars, errs):
    h = b.get_height()
    ax1.text(b.get_x() + b.get_width()/2, h + e + 0.8, f"{h:.1f}%", ha="center", va="bottom", fontsize=6.8, fontweight="bold")
ax1.annotate("-17.1 pp\nleakage", xy=(0.78, vals[1]+4.2), xytext=(0.45, 100.5), ha="center", fontsize=6.4, fontweight="bold", color="#900",
             arrowprops=dict(arrowstyle="->", lw=0.8, color="#900"))
ax1.annotate("-8.7 pp\nleakage", xy=(2.78, vals[3]+3.0), xytext=(2.45, 100.5), ha="center", fontsize=6.4, fontweight="bold", color="#900",
             arrowprops=dict(arrowstyle="->", lw=0.8, color="#900"))

# Panel (b): Pareto Frontier (Accuracy vs ONNX CPU Latency) across 5 Pretrained Models
archs = ["mobilenetv2_100", "efficientnet_b0", "resnet50", "convnext_tiny", "swin_tiny_patch4_window7_224"]
names = ["MobileNetV2\n(8.5 MB)", "EfficientNet-B0\n(15.3 MB)", "ResNet50\n(89.6 MB)", "ConvNeXt-T\n(106.2 MB)", "Swin-T\n(107.6 MB)"]
offsets = [(6, -12), (8, 3), (8, -8), (-18, -28), (-42, -24)]
pts_x, pts_y, sizes = [], [], []
for a in archs:
    r = k2_sum[(k2_sum["split"] == "clean_group") & (k2_sum["arch"] == a) & (k2_sum["pretrain"] == True) & (k2_sum["loss"] == "ce")].iloc[0]
    pts_x.append(r["onnx_ms"]); pts_y.append(r["acc_mean"] * 100); sizes.append(max(45, r["onnx_mb"] * 2.2))

# Also add ConvNeXt-T + Focal point
rf = k2_sum[(k2_sum["split"] == "clean_group") & (k2_sum["arch"] == "convnext_tiny") & (k2_sum["loss"] == "focal")].iloc[0]
ax2.scatter(pts_x, pts_y, s=sizes, c=["#2980B9", "#27AE60", "#7F8C8D", "#E67E22", "#8E44AD"], edgecolors="#111", lw=0.8, alpha=0.9, zorder=3)
ax2.scatter([55.58], [rf["acc_mean"] * 100], s=180, marker="*", c="#C0392B", edgecolors="#111", lw=0.7, zorder=4, label="ConvNeXt-T + Focal (91.9%)")
for (px, py, nm, off) in zip(pts_x, pts_y, names, offsets):
    ax2.annotate(f"{nm}\n{py:.1f}%", (px, py), xytext=off, textcoords="offset points", fontsize=6.0, fontweight="bold")
ax2.annotate("ConvNeXt-T + Focal\n91.9% (ECE 0.027)", (55.58, rf["acc_mean"]*100), xytext=(6, 4), textcoords="offset points", fontsize=6.0, color="#900", fontweight="bold")
ax2.set_title("(b) Accuracy vs. ONNX CPU Latency (Bubble = Model Size)", fontsize=7.8, fontweight="bold", pad=5)
ax2.set_xlabel("ONNX CPU Forward Latency (ms, Batch=1)", fontsize=7.5)
ax2.set_ylabel("Cleaned Test Acc (%)", fontsize=7.5)
ax2.set_xlim(0, 132); ax2.set_ylim(82.5, 95.0)
ax2.tick_params(axis="both", labelsize=6.8)
ax2.grid(True, ls="--", alpha=0.4)

fig.tight_layout(pad=0.6)
fig.savefig(OUT / "fig_leakage_pareto_1col.png", dpi=300)
plt.close(fig)

# ---------------------------------------------------------
# FIG B (1-col 3.48" 3x2 grid): All 5 Models Confusion Matrices (Readable in 1 column!)
# ---------------------------------------------------------
fig, axes = plt.subplots(3, 2, figsize=(3.48, 4.9), dpi=300)
short_titles = ["MobileNetV2 (87.3%)", "EfficientNet-B0 (87.8%)", "ResNet50 (85.3%)", "ConvNeXt-T CE (90.3%)", "ConvNeXt-T Focal (92.9%)", "Swin-Tiny (93.0%)"]
tags = [
    "mobilenetv2_100__clean__pre__ce__s0",
    "efficientnet_b0__clean__pre__ce__s0",
    "resnet50__clean__pre__ce__s0",
    "convnext_tiny__clean__pre__ce__s0",
    "convnext_tiny__clean__pre__focal__s0",
    "swin_tiny_patch4_window7_224__clean__pre__ce__s0",
]
lbls = ["ELS", "HLT", "LLS", "NUT", "RST"]
for ax, tag, ttl in zip(axes.flatten(), tags, short_titles):
    r0 = [r for r in k2_runs if r["tag"] == tag][0]
    cm = np.array(r0["cm"], dtype=float)
    cmn = cm / np.maximum(cm.sum(axis=1, keepdims=True), 1.0)
    ax.imshow(cmn, cmap="Blues", vmin=0, vmax=1)
    ax.set_title(ttl, fontsize=7.0, fontweight="bold", pad=3)
    ax.set_xticks(range(5)); ax.set_yticks(range(5))
    ax.set_xticklabels(lbls, fontsize=5.8)
    ax.set_yticklabels(lbls, fontsize=5.8)
    for i in range(5):
        for j in range(5):
            ax.text(j, i, f"{int(cm[i,j])}", ha="center", va="center",
                    fontsize=5.6, fontweight="bold" if i == j else "normal",
                    color="white" if cmn[i, j] > 0.55 else "black")
fig.suptitle("Cleaned Groundnut Raw_Data Test Confusion Matrices (N=442, Seed 0)", fontsize=7.8, fontweight="bold", y=0.995)
fig.tight_layout(pad=0.35, rect=[0, 0, 1, 0.97])
fig.savefig(OUT / "fig_cm_grid_1col.png", dpi=300)
plt.close(fig)

# Save clean compact copy of model_comparison & dup_clusters & k3 pairs
print("Generated compact IEEE figures in", OUT)
