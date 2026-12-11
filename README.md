# SmartAgri Advisor — Full-Stack Agricultural Platform & Leakage-Audited Leaf Pathology Research

[![Live Groundnut Swin-Tiny + Grad-CAM Demo](https://img.shields.io/badge/%F0%9F%A4%97%20Hugging%20Face-ZeroGPU%20Live%20Demo-brightgreen)](https://aniketkhandare-smartagri-ml-backend.hf.space)

**VIT Pune — Department of Computer Engineering | EDI (ET3001) | Group TY CSF-17**  
**Team:** Aniket Santosh Khandare (Leader), Krishna Dinesh Khiraiya, Sairaj Ramesh Khot, Ritesh Vijay Khotale  
**Guide:** Dr. Sangita Lade | **Industry Partner:** Vestige Agri

---

## Repository Structure

- `app/` — Flutter offline-capable mobile client (camera capture, EXIF stripping, SQLite sync queue)
- `backend/` — Django REST API gateway (8 modular apps, 11 database tables, JWT RBAC, Vestige stage schedules)
- `frontend/` — React + Vite administrative console (crop/stage CRUD, survey verification, analytics)
- `ml_service/` — FastAPI + ONNX Runtime inference engine fused with OpenWeatherMap rain-gating & soil NPK/pH dosage rules
- `ml_research/`
  - `hf_groundnut_space/` — Standalone Gradio ZeroGPU showcase (`Swin-Tiny` FP16 + Temperature Scaling `T=1.91` + Stage-3 `14×14` Grad-CAM, live at [`aniketkhandare-smartagri-ml-backend.hf.space`](https://aniketkhandare-smartagri-ml-backend.hf.space); `55.1 MB` checkpoint hosted on HF Hub)
  - `kaggle_kernels/` — All 3 Kaggle Tesla T4 experiment scripts (`k1_audit_smoke.py`, `k2_benchmark.py`, `k3_leakage.py`)
  - `kaggle_outputs/` — Complete CSV/JSON metrics, training logs, leak pair visuals, burst cluster plots, 5-model confusion matrices, and ConvNeXt Grad-CAM panels across **51 controlled runs**
  - `ieee_final_figs/` — Publication-ready Pareto latency & confusion matrix grid figures
  - `plantbench/` — Experiment plan & benchmark harness notes
- `documents/` — Verified final academic & research submissions (`TY_F_17_EDI_Project_Report.{pdf,docx}`, `SmartAgri_Advisor_Final_Presentation.{pptx,pdf}`, `Groundnut_IEEE_Research_Paper.{pdf,docx,tex}`, `FF180_SmartAgri_Advisor.{pdf,docx}`, `SmartAgri_Literature_Survey_20Papers.{pdf,xlsx}`, `TY_CSF_17_SDG_CO_PO_PSO_Mapping.{pdf,docx,xlsx}`, `Student_LogBook_TY_CSF_17.{pdf,docx}`)
- `scripts/` — Reproducible document/figure automation scripts

---

## Key Groundnut ML Research Highlights (Mendeley DOI `10.17632/22p2vcbxfk.3`)

1. **Forensic Pre-Split Leakage Discovery (`10,360` Images, `k3_leakage.py`):**
   - Exposed `dr_` Keras augmentation prefixes on **87.4% of train (`6,915/7,909`)** and **98.8% of test (`2,421/2,451`)** images in `Groundnut_Leaf_dataset`, with **44.5%** of test photos matching training photos at ResNet50 cosine similarity $\ge 0.90$ (0 exact MD5/`dhash` matches).
   - Grouping augmented siblings cleanly ($\cos \ge 0.94$, `4,149` clusters across 3 seeds) dropped MobileNetV2 accuracy by **-17.06 pp** (`96.55%` $\rightarrow$ `79.49%`) and ResNet50 by **-8.68 pp** (`98.06%` $\rightarrow$ `89.38%`).

2. **Leak-Free `Raw_Data` Deduplication (`3,058` Images $\rightarrow$ `2,941` Leaf Clusters, `k2_benchmark.py`):**
   - Audited `1200×800` field images (`0` corrupt, `0` EXIF bugs, `0` MD5 duplicates) and clustered **177 near-duplicate burst shots (`5.79%`)** via 64-bit `dhash <= 4` + within-class ResNet50 embeddings (`cos >= 0.955`) into **2,941 unique leaf groups** (`7-fold StratifiedGroupKFold`: `2,174` train / `442` val / `442` test, eliminating `106` cross-split leaks).

3. **5-Architecture 3-Seed Benchmark on Clean `Raw_Data`:**

| Architecture (Loss) | Params | Test Acc (%) | Macro-F1 (%) | ROC-AUC | Raw $\rightarrow$ T-Scaled ECE | ONNX Size / CPU Fwd |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Swin-Tiny (CE)** | 27.52M | **92.38 ± 0.52** | **94.14 ± 0.46** | **0.991** | `.047 → .031` | 107.58 MB / 116.38 ms |
| **ConvNeXt-Tiny (Focal)** | 27.82M | 91.86 ± 0.78 | 93.76 ± 0.75 | 0.989 | **`.027 → .028`** | 106.21 MB / 55.58 ms |
| ConvNeXt-Tiny (CE) | 27.82M | 90.35 ± 0.57 | 92.00 ± 0.30 | 0.987 | `.077 → .030` | 106.21 MB / 55.58 ms |
| **EfficientNet-B0 (CE)** | 4.01M | 87.71 ± 0.79 | 89.80 ± 0.87 | 0.984 | `.085 → .040` | **15.29 MB / 9.02 ms** |
| MobileNetV2 (CE) | 2.23M | 85.97 ± 1.36 | 87.75 ± 0.93 | 0.979 | `.069 → .044` | 8.48 MB / 8.91 ms |
| ResNet50 (CE) | 23.52M | 84.92 ± 1.07 | 86.00 ± 1.73 | 0.976 | `.054 → .030` | 89.64 MB / 38.27 ms |
