import os
import shutil
import pythoncom
import win32com.client
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = r"c:\Users\anike\Desktop\EDI SEM-5"
RAPPER_DIR = os.path.join(BASE_DIR, "ML-Rapper")
K2_DIR = os.path.join(RAPPER_DIR, "kaggle_outputs", "k2")
K3_DIR = os.path.join(RAPPER_DIR, "kaggle_outputs", "k3")
FIN_FIGS = os.path.join(BASE_DIR, "ieee_final_figs")

DOCX_OUT = os.path.join(BASE_DIR, "Groundnut_IEEE_Research_Paper.docx")
PDF_OUT = os.path.join(BASE_DIR, "Groundnut_IEEE_Research_Paper.pdf")

def set_columns(section, num_cols=2, space_inches=0.24):
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num_cols))
    cols.set(qn("w:space"), str(int(space_inches * 1440)))
    cols.set(qn("w:equalWidth"), "1")

def set_cell_margins(cell, top=26, bottom=26, left=34, right=34):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_shading(cell, hex_color):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>'))

def set_ieee_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="CCCCCC"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)

def add_sec_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text.upper())
    r.font.name = "Times New Roman"; r.font.size = Pt(9.5); r.font.bold = True
    return p

def add_sub_heading(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(9.5); r.font.italic = True; r.font.bold = True
    return p

def add_body(doc, text, indent=0.14):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.first_line_indent = Inches(indent)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2.0)
    p.paragraph_format.line_spacing = 1.02
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(9.5)
    return p

def add_bullet(doc, lead, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(0.15)
    p.paragraph_format.first_line_indent = Inches(-0.09)
    p.paragraph_format.space_before = Pt(0.5)
    p.paragraph_format.space_after = Pt(1.5)
    p.paragraph_format.line_spacing = 1.02
    r0 = p.add_run("• "); r0.font.name = "Times New Roman"; r0.font.size = Pt(9.2)
    r1 = p.add_run(lead); r1.font.name = "Times New Roman"; r1.font.size = Pt(9.2); r1.font.bold = True
    r2 = p.add_run(text); r2.font.name = "Times New Roman"; r2.font.size = Pt(9.2)
    return p

def add_fig(doc, img_path, caption, width_in=3.35):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(4)
    p_img.paragraph_format.space_after = Pt(1.5)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(img_path, width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(5)
    p_cap.paragraph_format.line_spacing = 0.98
    r = p_cap.add_run(caption)
    r.font.name = "Times New Roman"; r.font.size = Pt(7.8)
    return p_cap

def add_table_caption(doc, label, title):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    r1 = p.add_run(label + "\n"); r1.font.name = "Times New Roman"; r1.font.size = Pt(8); r1.font.bold = True
    r2 = p.add_run(title.upper()); r2.font.name = "Times New Roman"; r2.font.size = Pt(7.8)
    return p

def make_table(doc, headers, rows_data, col_widths, bold_cols=None, font_sz=7.3):
    t = doc.add_table(rows=len(rows_data) + 1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_ieee_table_borders(t)
    for r_idx, row in enumerate(t.rows):
        row._tr.get_or_add_trPr().append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        for i, w in enumerate(col_widths):
            row.cells[i].width = Inches(w)
    for i, h in enumerate(headers):
        c = t.cell(0, i); c.text = h; set_cell_shading(c, "EEF2F7"); set_cell_margins(c, 28, 28, 24, 24)
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i > 0 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.keep_with_next = True
        p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(font_sz); p.runs[0].font.bold = True
    for r_i, vals in enumerate(rows_data, start=1):
        for c_i, val in enumerate(vals):
            c = t.cell(r_i, c_i); c.text = val; set_cell_margins(c, 24, 24, 24, 24)
            p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_i > 0 else WD_ALIGN_PARAGRAPH.LEFT
            if r_i < len(rows_data):
                p.paragraph_format.keep_with_next = True
            p.runs[0].font.name = "Times New Roman"; p.runs[0].font.size = Pt(font_sz)
            if bold_cols and c_i in bold_cols:
                p.runs[0].font.bold = True
    p_sp = doc.add_paragraph(); p_sp.paragraph_format.space_before = Pt(0); p_sp.paragraph_format.space_after = Pt(3)
    return t

def build_paper():
    doc = docx.Document()

    sec0 = doc.sections[0]
    sec0.page_width = Inches(8.5); sec0.page_height = Inches(11.0)
    sec0.top_margin = Inches(0.68); sec0.bottom_margin = Inches(0.75)
    sec0.left_margin = Inches(0.60); sec0.right_margin = Inches(0.60)
    set_columns(sec0, 1)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"; normal.font.size = Pt(9.5); normal.font.color.rgb = RGBColor(0, 0, 0)

    # Title & Authors
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(5)
    r_t = p_title.add_run(
        "Beyond Inflated Accuracy: Exposing Pre-Split Augmentation Leakage, Burst-Shot Duplicates, "
        "and Calibration–Latency Tradeoffs in Groundnut Leaf Disease Classification"
    )
    r_t.font.name = "Times New Roman"; r_t.font.size = Pt(18.5); r_t.font.bold = True

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_after = Pt(2)
    r_a = p_auth.add_run(
        "Aniket Santosh Khandare, Krishna Dinesh Khiraiya, Sairaj Ramesh Khot, "
        "Ritesh Vijay Khotale, and Sangita Lade"
    )
    r_a.font.name = "Times New Roman"; r_a.font.size = Pt(10.5)

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_after = Pt(8)
    r_af = p_aff.add_run(
        "Department of Computer Engineering, Vishwakarma Institute of Technology, Pune, India\n"
        "{aniket.khandare24, krishna.khiraiya24, sairaj.khot24, ritesh.khotale24, sangita.lade}@vit.edu"
    )
    r_af.font.name = "Times New Roman"; r_af.font.size = Pt(8.8); r_af.font.italic = True

    sec1 = doc.add_section(WD_SECTION.CONTINUOUS)
    sec1.page_width = Inches(8.5); sec1.page_height = Inches(11.0)
    sec1.top_margin = Inches(0.68); sec1.bottom_margin = Inches(0.75)
    sec1.left_margin = Inches(0.60); sec1.right_margin = Inches(0.60)
    set_columns(sec1, 2, space_inches=0.24)

    # Abstract
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_after = Pt(3.5); p_abs.paragraph_format.line_spacing = 1.02
    r_ab1 = p_abs.add_run("Abstract—")
    r_ab1.font.name = "Times New Roman"; r_ab1.font.size = Pt(9); r_ab1.font.bold = True; r_ab1.font.italic = True
    r_ab2 = p_abs.add_run(
        "Deep learning studies on crop leaf disease classification frequently report accuracies above 96%–98% while overlooking "
        "pre-split augmentation leakage, burst-shot near-duplicates, probability calibration, and edge deployment latency. "
        "In this study, we conduct a rigorous, 51-run empirical audit and multi-architecture benchmark centered on an open-access "
        "Karnataka groundnut (Arachis hypogaea) field dataset (Mendeley DOI: 10.17632/22p2vcbxfk.3). First, programmatic auditing "
        "of the 10,360-image pre-split archive demonstrates that 87.4% of train and 98.8% of test files carry synthetic dr_ "
        "augmentation prefixes, with 44.5% of official test samples matching same-class training images at ResNet50 cosine similarity "
        ">= 0.90. Removing this leakage via embedding-clustered StratifiedGroupKFold causes 3-seed test accuracy to drop by -17.06 "
        "percentage points on MobileNetV2 (96.55% to 79.49%) and -8.68 points on ResNet50 (98.06% to 89.38%). Second, auditing the "
        "3,058 un-augmented Raw_Data photographs (1200x800, 5 classes) using 64-bit dhash and ResNet50 embeddings identifies 177 "
        "burst-shot near-duplicate images (5.79%) across 2,941 leaf clusters, eliminating 106 split-leaked samples. On this leak-free "
        "benchmark across five pretrained families (3 seeds each), Swin-Tiny achieves the highest accuracy (92.38% ± 0.52%, Macro-F1 "
        "94.14% ± 0.46%), followed by ConvNeXt-Tiny with Focal loss (91.86% ± 0.78% accuracy, lowest raw ECE 0.027), ConvNeXt-Tiny "
        "with cross-entropy (90.35% ± 0.57%), EfficientNet-B0 (87.71% ± 0.79% at 9.02 ms ONNX CPU latency), MobileNetV2 (85.97% ± 1.36% "
        "at 8.91 ms), and ResNet50 (84.92% ± 1.07%). ImageNet pretraining adds +13.04 and +8.68 percentage points over from-scratch "
        "training, while confusion matrices and Grad-CAM confirm Early Leaf Spot vs. Healthy Leaf as the sole primary clinical bottleneck."
    )
    r_ab2.font.name = "Times New Roman"; r_ab2.font.size = Pt(9); r_ab2.font.bold = True

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY; p_kw.paragraph_format.space_after = Pt(5)
    r_k1 = p_kw.add_run("Index Terms—")
    r_k1.font.name = "Times New Roman"; r_k1.font.size = Pt(9); r_k1.font.bold = True; r_k1.font.italic = True
    r_k2 = p_kw.add_run(
        "groundnut leaf disease, data leakage, augmentation before splitting, perceptual hashing, "
        "Swin Transformer, ConvNeXt, EfficientNet, MobileNetV2, calibration, Grad-CAM, ONNX Runtime."
    )
    r_k2.font.name = "Times New Roman"; r_k2.font.size = Pt(9); r_k2.font.bold = True

    # ---- SECTION I ----
    add_sec_heading(doc, "I. Introduction")
    add_body(doc,
        "Foliar fungal and nutritional disorders—including early leaf spot (Cercospora arachidicola), late leaf spot "
        "(Phaeoisariopsis personata), and leaf rust (Puccinia arachidis)—cause severe yield degradation in groundnut "
        "(Arachis hypogaea), a major oilseed crop for smallholder farmers. Although convolutional neural networks (CNNs) and "
        "vision transformers routinely exceed 95% classification accuracy in published benchmarks [1], [6], field deployment inside "
        "advisory platforms such as SmartAgri Advisor exposes sharp discrepancies between benchmark metrics and real-farm reliability [2].", indent=0.0)
    add_body(doc,
        "A primary, under-reported cause of this gap is dataset construction hygiene. Public agricultural repositories frequently release "
        "pre-augmented folders or burst-shot field photographs without grouping leaf instances prior to train–test partitioning [3]. "
        "When rotated, zoomed, or shifted augmentations of the same physical leaf enter both training and test splits, neural classifiers "
        "memorize leaf geometry and background texture rather than pathological lesions. Simultaneously, many recent agricultural studies "
        "deploy heavy transformer pipelines without evaluating probability calibration (Expected Calibration Error, ECE) or CPU inference "
        "latency required for low-cost rural deployment [6], [7].")
    add_body(doc,
        "In this paper, we perform an end-to-end empirical investigation on the Koppal, Karnataka groundnut archive [3] across 51 "
        "controlled training runs on Kaggle T4 GPUs. Our work establishes four concrete contributions: "
        "(1) a quantitative forensic audit proving pre-split augmentation leakage across 10,360 images—where MobileNetV2 and ResNet50 "
        "lose 17.06 and 8.68 percentage points respectively once embedding-similar siblings are grouped cleanly; "
        "(2) a 64-bit dhash plus ResNet50 embedding deduplication pipeline on the 3,058 un-augmented Raw_Data photos removing 106 "
        "leakage risks across 2,941 leaf clusters; "
        "(3) a 3-seed benchmark across five diverse pretrained backbones (MobileNetV2, EfficientNet-B0, ResNet50, ConvNeXt-Tiny, "
        "and Swin-Tiny) paired with Scratch vs. ImageNet, Focal/Weighted-CE loss, Temperature Scaling, and ONNX CPU latency profiling; and "
        "(4) per-class error and Grad-CAM interpretability analyses isolating subtle Early Leaf Spot vs. Healthy chlorosis as the core diagnostic frontier.")

    # ---- SECTION II ----
    add_sec_heading(doc, "II. Related Work")
    add_body(doc,
        "Comprehensive surveys by Li et al. [1] catalog hundreds of CNN leaf classifiers achieving 80%–99% within-dataset accuracy, "
        "yet emphasize complex field backgrounds and cross-domain drops as unsolved bottlenecks. Demonstrating this gap quantitatively, "
        "Krishna et al. [2] reported that EfficientNet-B3 achieved 80.19% on combined web imagery but fell to 73.31% on in-the-wild PlantDoc frames.", indent=0.0)
    add_body(doc,
        "For groundnut specifically, Aishwarya and Reddy [3] introduced a field dataset from Koppal, Karnataka containing both raw "
        "photographs and expanded pre-processed folders. Leveraging groundnut imagery, Suresh and Seetharaman [6] proposed a hybrid "
        "optimization framework (GLD-HML) reporting 96.50% with Swin Transformer over ResNet and Inception-v3, Qureshi [5] integrated "
        "ResNet50+DenseNet121 with few-shot learning (GNut) for imbalanced classes, and Wassan et al. [7] evaluated custom CNN severity grading "
        "on 3,058 images. Related crop studies—including ConvNeXt improvements on soybean [4], hybrid CNN-GNN attention [9], Squeeze-and-Excitation "
        "CNNs on chilli [10], Mask R-CNN lesion segmentation [11], and weather/soil recommendation pipelines [12], [13]—predominantly report top-line "
        "accuracy on fixed or pre-augmented splits. Unlike prior work, we audit the groundnut dataset files directly, isolate the true magnitude "
        "of pre-split augmentation leakage, and jointly optimize accuracy, calibration, and ONNX CPU inference speed.")

    # ---- SECTION III ----
    add_sec_heading(doc, "III. Dataset Hygiene & Leakage Audits")
    add_sub_heading(doc, "A. Audit 1: Pre-Split Augmentation Leakage (N = 10,360)")
    add_body(doc,
        "The Mendeley groundnut v3 archive [3] bundles two separate folder hierarchies: Groundnut_Leaf_dataset (10,360 resized 256x256 "
        "RGB images across 6 classes including early_rust_1, partitioned into 7,909 train and 2,451 test files; 1 hidden '.jpg' non-image "
        "entry in train/early_rust_1) and Raw_Data (3,058 un-augmented 1200x800 images across 5 classes). Inspecting filenames and Metadata.xlsx "
        "in the 10,360-image archive revealed that 6,915 of 7,909 train files (87.4%) and 2,421 of 2,451 test files (98.8%) carry dr_ prefixes "
        "characteristic of Keras ImageDataGenerator augmentation applied prior to splitting.", indent=0.0)
    add_body(doc,
        "Because continuous random zoom, shift, and rotation evade exact byte/pixel hashes (0 exact MD5 or dihedral dhash matches across splits), "
        "we extracted L2-normalized ImageNet-pretrained ResNet50 embeddings across all 10,360 images and computed nearest-neighbor cosine similarity "
        "from every official test image (n = 2,451) to same-class training images. Results confirm widespread cross-split overlap: mean nearest-neighbor "
        "similarity is 0.887 (median 0.887, 90th percentile 0.955), with 70.7% of test images >= 0.85, 44.5% >= 0.90, and 32.0% >= 0.93. As shown in Fig. 1, "
        "test images dr_4_5711.jpg, dr_4_9147.jpg, and dr_4_5534.jpg (cos = 0.972–0.973) are augmented reflections/rotations of the exact leaves in training.", indent=0.14)

    add_fig(doc, os.path.join(K3_DIR, "k3_nn_leakage_pairs.png"),
            "Fig. 1. Nearest-neighbor ResNet50 embedding matches between official pre-split 10k test images (top) and same-class training images (bottom), confirming rotated/zoomed augmented copies of identical leaves across splits.")

    add_body(doc,
        "To quantify how severely this leakage inflates performance, we trained MobileNetV2 and ResNet50 (3 seeds each, 12 epochs) under two regimes: "
        "(i) the official pre-split 7,909/2,451 partition (with 15% val carved from train), and (ii) a leak-free 5-fold StratifiedGroupKFold split "
        "after within-class connected-component clustering at cosine >= 0.94 (4,149 leaf groups). As shown in Table I and Fig. 2(a), removing pre-split "
        "leakage reduces MobileNetV2 test accuracy by -17.06 percentage points (96.55% to 79.49%) and ResNet50 by -8.68 points (98.06% to 89.38%).")

    add_table_caption(doc, "TABLE I", "Pre-Split 10k Archive Leakage Ablation (6 Classes, 3 Seeds)")
    make_table(doc,
               ["Model", "Split Regime", "Acc (%)", "Macro-F1 (%)", "Drop (pp)"],
               [
                   ("MobileNetV2", "Official Leaky (dr_)", "96.55 ± 0.12", "96.49 ± 0.13", "—"),
                   ("MobileNetV2", "Clustered Clean (cos>=0.94)", "79.49 ± 5.74", "83.49 ± 3.11", "-17.06"),
                   ("ResNet50", "Official Leaky (dr_)", "98.06 ± 0.38", "98.05 ± 0.38", "—"),
                   ("ResNet50", "Clustered Clean (cos>=0.94)", "89.38 ± 3.32", "90.34 ± 2.11", "-8.68"),
               ],
               [0.82, 1.18, 0.56, 0.56, 0.42], bold_cols={4}, font_sz=6.9)

    add_fig(doc, os.path.join(FIN_FIGS, "fig_leakage_pareto_1col.png"),
            "Fig. 2. (a) Accuracy collapse on the 10k archive once pre-split augmented siblings are grouped cleanly; (b) accuracy vs. ONNX CPU forward latency Pareto frontier on cleaned Raw_Data.", width_in=3.30)

    add_sub_heading(doc, "B. Audit 2: Raw_Data Integrity & Burst Deduplication (N = 3,058)")
    add_body(doc,
        "Auditing the 3,058 un-augmented Raw_Data photos found 0 corrupt images, 0 non-zero EXIF orientation bugs, 0 exact MD5 duplicates, and 100% "
        "uniform 1200x800 resolution (median Laplacian blur variance 1,066.6; min > 15). However, Raw_Data exhibits a 4.11:1 class imbalance: "
        "Healthy Leaf (929), Early Leaf Spot (885), Late Leaf Spot (689), Nutrition Deficiency (329), and Rust (226). Moreover, combining 64-bit "
        "perceptual difference hashing (dhash <= 4) with within-class ResNet50 embedding clustering (cos >= 0.955) grouped 177 near-duplicate burst shots "
        "(5.79% of Raw_Data) into shared leaf clusters (2,941 total groups, max cluster size 14). As illustrated in Fig. 3, these clusters capture "
        "handheld burst sequences of identical diseased leaves. Under a naive image-level 70/15/15 split, 106 cluster images leaked across partitions; "
        "we instead apply StratifiedGroupKFold (7 folds: 5 train / 1 val / 1 test), creating a strictly leak-free split of 2,174 train, 442 val, and 442 test images.", indent=0.0)

    add_fig(doc, os.path.join(K2_DIR, "k2_dup_clusters.png"),
            "Fig. 3. Representative burst-shot duplicate clusters in Raw_Data caught by dhash <= 4 or ResNet50 cosine >= 0.955 (e.g., cluster g2265 showing identical Late Leaf Spot lesions).")

    # ---- SECTION IV ----
    add_sec_heading(doc, "IV. Experimental Protocol")
    add_body(doc,
        "All experiments ran on Kaggle Tesla T4 GPUs (15.64 GB VRAM, PyTorch 2.11, timm 1.0.30) with mixed-precision fp16 and gradient clipping "
        "(norm <= 1.0 after scaler.unscale_). We benchmarked five diverse pretrained families on the cleaned Raw_Data split across 3 random seeds (0, 1, 2): "
        "MobileNetV2 (mobilenetv2_100, 2.23M params [8]), EfficientNet-B0 (4.01M), ResNet50 (23.52M), ConvNeXt-Tiny (27.82M), and hierarchical Swin-Tiny "
        "(swin_tiny_patch4_window7_224, 27.52M). Images were cached at 256px short side and augmented during training with RandomResizedCrop (224x224, scale 0.5–1.0), "
        "flips, +/-20 deg rotation, and color jitter. Models trained for 15 epochs (20 epochs from scratch) with AdamW (weight decay 0.05), 1-epoch linear warmup, "
        "cosine decay, differential head LR (10x body LR: 3e-4 CNNs, 1e-4 ConvNeXt/Swin, 1e-3 scratch), and early stopping on validation Macro-F1 (patience 6).", indent=0.0)
    add_body(doc,
        "Beyond baseline cross-entropy (CE), we evaluated class-weighted CE (WCE) and Focal loss (gamma = 2.0) on MobileNetV2 and ConvNeXt-Tiny, "
        "post-hoc Temperature Scaling fitted exclusively on validation logits to evaluate Expected Calibration Error (ECE), border-only vs. center-only occlusion tests "
        "(occluding the central 60% vs. outer 20% border), ONNX Runtime CPU forward latency (opset 17, batch 1, 50 runs), and Grad-CAM visual attribution.")

    # ---- SECTION V ----
    add_sec_heading(doc, "V. Results & Discussion")
    add_sub_heading(doc, "A. Five-Architecture Benchmark & Edge Tradeoffs")
    add_body(doc,
        "Table II and Fig. 4 present the 3-seed mean ± standard deviation metrics across all five pretrained architectures on cleaned Raw_Data. "
        "Swin-Tiny achieved the highest overall classification performance (92.38% ± 0.52% accuracy, 94.14% ± 0.46% Macro-F1, 0.9906 macro ROC-AUC), "
        "closely matched by ConvNeXt-Tiny trained with Focal loss (91.86% ± 0.78% accuracy, 93.76% ± 0.75% Macro-F1, 0.9892 AUC). Among lightweight models, "
        "EfficientNet-B0 outperformed both MobileNetV2 (+1.74 pp accuracy, +2.05 pp F1) and ResNet50 (+2.79 pp accuracy) while exporting to just 15.29 MB "
        "with 9.02 ms ONNX CPU forward latency—nearly 13x faster than Swin-Tiny (116.38 ms, 107.58 MB). Standard ResNet50 trailed every other pretrained family (84.92%).", indent=0.0)

    add_table_caption(doc, "TABLE II", "5-Pretrained-Model Benchmark on Cleaned Raw_Data (3 Seeds, Mean ± Std)")
    make_table(doc,
               ["Model (Loss)", "Params", "Acc (%)", "Macro-F1 (%)", "AUC", "ECE->T", "ONNX (MB/ms)"],
               [
                   ("MobileNetV2 (CE)", "2.23M", "85.97±1.36", "87.75±0.93", "0.979", ".069->.044", "8.48 / 8.91"),
                   ("EfficientNet-B0 (CE)", "4.01M", "87.71±0.79", "89.80±0.87", "0.984", ".085->.040", "15.29 / 9.02"),
                   ("ResNet50 (CE)", "23.52M", "84.92±1.07", "86.00±1.73", "0.976", ".054->.030", "89.64 / 38.27"),
                   ("ConvNeXt-T (CE)", "27.82M", "90.35±0.57", "92.00±0.30", "0.987", ".077->.030", "106.2 / 55.58"),
                   ("ConvNeXt-T (Focal)", "27.82M", "91.86±0.78", "93.76±0.75", "0.989", ".027->.028", "106.2 / 55.58"),
                   ("Swin-Tiny (CE)", "27.52M", "92.38±0.52", "94.14±0.46", "0.991", ".047->.031", "107.6 / 116.4"),
               ],
               [0.92, 0.36, 0.52, 0.52, 0.30, 0.44, 0.50], bold_cols={2, 3}, font_sz=6.2)

    add_fig(doc, os.path.join(K2_DIR, "k2_model_comparison.png"),
            "Fig. 4. (a) 3-seed mean accuracy and Macro-F1 across the 5 pretrained backbones on cleaned Raw_Data; (b) validation Macro-F1 convergence trajectories (seed 0).")

    add_sub_heading(doc, "B. Pretraining, Imbalance, Split & Occlusion Ablations")
    add_body(doc,
        "Table III summarizes our controlled ablations. First, ImageNet transfer learning is indispensable on 2,174 field training samples: pretraining boosts "
        "MobileNetV2 from 72.93% to 85.97% (+13.04 pp) and ResNet50 from 76.24% to 84.92% (+8.68 pp). Second, Focal loss improves ConvNeXt-Tiny (+1.51 pp accuracy, "
        "+1.76 pp F1) and delivers natively calibrated probabilities (ECE 0.027 without post-hoc scaling, whereas CE-trained models require Temperature Scaling to drop "
        "from 0.069–0.085 down to 0.030–0.044). Conversely, WCE and Focal loss slightly lowered MobileNetV2 accuracy (84.77% and 84.16%), showing higher-capacity "
        "ConvNeXt features better exploit hard-example weighting. Third, on Raw_Data (only 5.79% burst duplicates), the naive random split scores similarly to the "
        "cleaned group split (91.46% vs. 90.35% on ConvNeXt-Tiny; 85.28% vs. 85.97% on MobileNetV2)—confirming that catastrophic leakage on this dataset stems "
        "primarily from the 10k dr_ pre-augmentation pipeline rather than raw burst duplicates alone. Fourth, masking the central 60% leaves border-only accuracy at "
        "72.6%–89.8% (vs. 80.8%–88.5% center-only), reflecting dense field canopies where infected leaves frequently extend to frame edges.", indent=0.0)

    add_table_caption(doc, "TABLE III", "Controlled Ablations on Raw_Data (3-Seed Mean ± Std)")
    make_table(doc,
               ["Ablation Study", "Acc (%)", "F1 (%)", "ECE->T", "Bdr / Ctr (%)"],
               [
                   ("MobileNetV2 Scratch (20ep)", "72.93±2.27", "73.26±2.16", ".049->.050", "53.7 / 61.9"),
                   ("ResNet50 Scratch (20ep)", "76.24±0.82", "77.76±1.11", ".056->.050", "56.7 / 77.7"),
                   ("MobileNetV2 Weighted CE", "84.77±1.02", "86.41±1.08", ".078->.036", "79.7 / 82.4"),
                   ("MobileNetV2 Focal (g=2)", "84.16±1.04", "86.17±0.66", ".031->.030", "79.0 / 79.4"),
                   ("ConvNeXt-T Weighted CE", "89.74±2.52", "92.09±1.61", ".073->.031", "86.3 / 87.2"),
                   ("ConvNeXt-T Naive Random Split", "91.46±0.74", "92.33±0.54", ".073->.035", "86.3 / 88.9"),
               ],
               [1.26, 0.56, 0.56, 0.52, 0.64], font_sz=6.5)

    add_sub_heading(doc, "C. Per-Class Error Analysis & Grad-CAM Interpretability")
    add_body(doc,
        "Fig. 5 and Table IV expose the exact biological structure of errors on the 442-image test set. Despite the 4.11:1 dataset imbalance, all top models achieve "
        "94%–99.5% F1 on Late Leaf Spot, Nutrition Deficiency, and minority Rust (28 test samples). Nearly every error across all architectures occurs strictly along "
        "the Early Leaf Spot (ELS) vs. Healthy Leaf (HLT) boundary: ResNet50 misclassifies 40/140 ELS leaves (29%) as healthy, MobileNetV2 misclassifies 29/140 (21%), "
        "whereas ConvNeXt-Tiny and Swin-Tiny reduce this miss rate to 16 (11%) and 18 (13%), raising ELS F1 from 77.9% (MobileNetV2) to 88.2% (Swin-Tiny).", indent=0.0)

    add_table_caption(doc, "TABLE IV", "3-Seed Per-Class Precision / Recall / F1 (%) on Cleaned Raw_Data")
    make_table(doc,
               ["Class (n)", "MobileNetV2 (CE)", "ConvNeXt-T (Focal)", "Swin-Tiny (CE)"],
               [
                   ("Early Leaf Spot (140)", "82.8 / 73.6 / 77.9", "91.0 / 83.3 / 87.0", "90.5 / 86.0 / 88.2"),
                   ("Healthy Leaf (128)", "78.2 / 87.0 / 82.4", "84.6 / 91.7 / 88.0", "86.1 / 91.9 / 88.9"),
                   ("Late Leaf Spot (98)", "97.6 / 98.0 / 97.8", "99.3 / 99.7 / 99.5", "100 / 99.0 / 99.5"),
                   ("Nutrition Defic. (48)", "92.6 / 93.8 / 93.1", "96.8 / 99.3 / 98.0", "96.6 / 96.5 / 96.5"),
                   ("Rust (28)", "87.2 / 88.1 / 87.6", "97.6 / 95.2 / 96.4", "98.8 / 96.4 / 97.6"),
               ],
               [1.04, 0.84, 0.84, 0.84], font_sz=6.5)

    add_fig(doc, os.path.join(FIN_FIGS, "fig_cm_grid_1col.png"),
            "Fig. 5. Seed-0 test confusion matrices (N = 442) across all 5 pretrained families + ConvNeXt-T Focal. Late Leaf Spot, Nutrition Deficiency, and Rust separate cleanly; nearly all errors sit between Early Leaf Spot (ELS) and Healthy (HLT).", width_in=3.32)

    add_body(doc,
        "Fig. 6 visualizes Grad-CAM attributions from ConvNeXt-Tiny. On true positives (top row), heatmaps localize necrotic late-leaf-spot and rust pustules accurately; "
        "on failures (bottom row), misclassifications arise from subtle chlorotic spots on dense canopy shots (bottom-right) or sunlit specular leaf glare misread as early chlorosis.")

    add_fig(doc, os.path.join(K2_DIR, "k2_gradcam.png"),
            "Fig. 6. ConvNeXt-Tiny Grad-CAM overlays: top row shows confident lesion localization across classes; bottom row reveals overconfident confusion between Healthy and subtle Early Leaf Spot symptoms.")

    # ---- SECTION VI ----
    add_sec_heading(doc, "VI. Deployment Context & Limitations")
    add_body(doc,
        "Within the deployed SmartAgri Advisor microservice (FastAPI + Django REST + React + Flutter), these results directly inform production model selection. "
        "Unlike our earlier multi-crop baseline—which exported MobileNetV2 (8.74 MiB, 32.17 ms end-to-end CPU latency including PIL JPEG decoding, paired with "
        "OpenWeatherMap 24h rain gating at pop > 0.60 and soil N < 40 / pH [6.0, 7.5] dosage scaling)—upgrading the server-side CPU model to EfficientNet-B0 delivers "
        "+1.74 pp accuracy and +2.05 pp F1 at virtually identical ONNX forward latency (9.02 ms vs. 8.91 ms, 15.29 MB), while ConvNeXt-Tiny + Focal raises Macro-F1 to "
        "93.76% with strong raw calibration (0.027 ECE) at 55.58 ms CPU forward time. Consistent with our prior soybean hygiene finding (where two classes with "
        "100% black-felt calibration cards inflated F1 to 1.00/0.90 and had to be dropped), deploying calibrated models alongside survey-officer human review prevents "
        "overconfident ELS errors shown in Fig. 6.", indent=0.0)
    add_body(doc,
        "Two limitations remain for future work: first, Raw_Data excludes the sixth early_rust class present only in the pre-augmented 10k archive and reflects "
        "one geographic district (Koppal, Karnataka); second, cross-regional evaluation against independent groundnut datasets (e.g., West Bengal Mendeley x6x5jkk873) "
        "is required to verify out-of-distribution generalization.")

    # ---- SECTION VII ----
    add_sec_heading(doc, "VII. Conclusion")
    add_body(doc,
        "This paper demonstrates that benchmark reliability in plant disease classification depends as heavily on dataset partitioning integrity as on neural "
        "architecture choice. By auditing the 10,360-image Karnataka groundnut release, we exposed 98.8% test-split dr_ augmentation leakage that artificially inflates "
        "MobileNetV2 by +17.06 pp and ResNet50 by +8.68 pp. Across 39 leak-free Raw_Data experiments deduplicated via perceptual hashing and ResNet50 embeddings, "
        "Swin-Tiny (92.38% accuracy, 94.14% F1) and ConvNeXt-Tiny + Focal (91.86% accuracy, 0.027 ECE) establish top accuracy and calibration, while EfficientNet-B0 "
        "(87.71% accuracy, 9.02 ms ONNX CPU latency) provides the strongest edge deployment tradeoff.", indent=0.0)

    # ---- REFERENCES ----
    add_sec_heading(doc, "References")
    refs = [
        "[1] L. Li, S. Zhang, and B. Wang, \"Plant disease detection and classification by deep learning—a review,\" IEEE Access, vol. 9, pp. 56683–56698, 2021, doi: 10.1109/ACCESS.2021.3069646.",
        "[2] Krishna et al., \"Plant leaf disease detection using deep learning: A multi-dataset approach,\" J, vol. 8, no. 1, art. 4, MDPI, 2025.",
        "[3] M. P. Aishwarya and A. P. Reddy, \"Dataset of groundnut plant leaf images for classification and detection,\" Data in Brief, vol. 48, p. 109185, 2023, doi: 10.1016/j.dib.2023.109185. Dataset: Mendeley Data v3, doi: 10.17632/22p2vcbxfk.3.",
        "[4] Q. Wu et al., \"A classification method for soybean leaf diseases based on an improved ConvNeXt model,\" Scientific Reports, vol. 13, 2023, doi: 10.1038/s41598-023-46492-3.",
        "[5] I. Qureshi, \"Integrating few-shot learning and multimodal image enhancement in GNut: A novel approach to groundnut leaf disease detection,\" Computers, vol. 13, no. 12, art. 306, MDPI, 2024, doi: 10.3390/computers13120306.",
        "[6] Suresh and K. Seetharaman, \"Real-time automatic detection and classification of groundnut leaf disease using hybrid machine learning techniques,\" Multimedia Tools and Applications, 2023.",
        "[7] S. Wassan, O. H. Cho, and S. A. AlQahtani, \"Automated detection of groundnut plant leaf diseases using convolutional neural networks,\" Legume Research, art. LRF-814, 2025.",
        "[8] M. Sandler, A. Howard, M. Zhu, A. Zhmoginov, and L. Chen, \"MobileNetV2: Inverted residuals and linear bottlenecks,\" in Proc. IEEE/CVF CVPR, 2018, pp. 4510–4520.",
        "[9] M. A. Jahin, S. Soudeep, M. F. Mridha, M. J. Hossen, and N. Dey, \"Soybean disease detection via interpretable hybrid CNN-GNN: Integrating MobileNetV2 and GraphSAGE with cross-modal attention,\" arXiv:2503.01284, 2025.",
        "[10] B. N. Naik, R. Malmathanraj, and P. Palanisamy, \"Detection and classification of chilli leaf disease using a squeeze-and-excitation-based CNN model,\" Ecological Informatics, 2022, ScienceDirect PII: S1574954122001121.",
        "[11] D. V. Leite, A. V. de Brito, G. G. Faccioli, and G. H. S. Vieira, \"Deep learning models for detection and severity assessment of Cercospora leaf spot in chili peppers under natural conditions,\" PMC12251717, 2024.",
        "[12] H. Afzal et al., \"Incorporating soil information with machine learning for crop recommendation to improve agricultural output,\" Scientific Reports, 2025, doi: 10.1038/s41598-025-88676-z.",
        "[13] S. S. Ganorkar, N. Deshmukh, A. Bihone, P. Chandankhede, and N. Tembhurne, \"Crop recommendation using machine learning based on soil, weather,\" IJRASET, vol. 13, no. 4, 2025."
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.left_indent = Inches(0.20)
        p.paragraph_format.first_line_indent = Inches(-0.20)
        p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(1.4); p.paragraph_format.line_spacing = 1.0
        r = p.add_run(ref); r.font.name = "Times New Roman"; r.font.size = Pt(7.8)

    doc.save(DOCX_OUT)
    print("Saved DOCX:", DOCX_OUT)
    shutil.copy2(DOCX_OUT, os.path.join(RAPPER_DIR, os.path.basename(DOCX_OUT)))

    pythoncom.CoInitialize()
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        dcom = word.Documents.Open(os.path.abspath(DOCX_OUT))
        dcom.SaveAs(os.path.abspath(PDF_OUT), FileFormat=17)
        dcom.Close(); word.Quit()
        shutil.copy2(PDF_OUT, os.path.join(RAPPER_DIR, os.path.basename(PDF_OUT)))
        print("Saved PDF:", PDF_OUT)
    finally:
        pythoncom.CoUninitialize()

if __name__ == "__main__":
    build_paper()
