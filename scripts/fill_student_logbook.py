import os
import shutil
import docx
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls
import pythoncom
import win32com.client


SRC_DOCX = r"C:\Users\anike\Downloads\Student LogBook.docx"
OUT_DOCX = r"c:\Users\anike\Desktop\EDI SEM-5\Student_LogBook_TY_CSF_17.docx"
OUT_PDF = r"c:\Users\anike\Desktop\EDI SEM-5\Student_LogBook_TY_CSF_17.pdf"
MIRROR_DOCX = r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\Student_LogBook_TY_CSF_17.docx"
MIRROR_PDF = r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\Student_LogBook_TY_CSF_17.pdf"


def strip_numbering(p):
    pPr = p._p.pPr
    if pPr is not None:
        numPr = pPr.find(qn("w:numPr"))
        if numPr is not None:
            pPr.remove(numPr)
    # Remove any explicit <w:br w:type="page"/> page breaks inside spacer runs
    for br in list(p._p.iter(qn("w:br"))):
        if br.get(qn("w:type")) == "page":
            br.getparent().remove(br)
    p.paragraph_format.left_indent = Pt(0)
    p.paragraph_format.first_line_indent = Pt(0)


def set_para_text(p, text, size=10.5, bold=False, italic=False, color=None, align=None, space_before=None, space_after=None, keep_with_next=False):
    strip_numbering(p)
    p.text = ""
    if align is not None:
        p.alignment = align
    if space_before is not None:
        p.paragraph_format.space_before = Pt(space_before)
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if keep_with_next:
        p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color is not None:
        run.font.color.rgb = color
    return run


def set_label_value_para(p, label, value, size=12.0, space_after=4):
    p.text = ""
    p.paragraph_format.space_after = Pt(space_after)
    r1 = p.add_run(label)
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(size)
    r1.bold = True
    r2 = p.add_run(value)
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(size)
    r2.bold = False


def set_cell_text(cell, text, size=9.0, bold=False, italic=False, color=None, align=WD_ALIGN_PARAGRAPH.LEFT, bg=None, pad_v=1.5):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(pad_v)
    p.paragraph_format.space_after = Pt(pad_v)
    p.paragraph_format.line_spacing = 1.05
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    if color is not None:
        r.font.color.rgb = color
    if bg:
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{bg}"/>')
        cell._tc.get_or_add_tcPr().append(shading)


def prevent_row_split(table):
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        if trPr.find(qn("w:cantSplit")) is None:
            trPr.append(OxmlElement("w:cantSplit"))


def repeat_header_row(row):
    trPr = row._tr.get_or_add_trPr()
    if trPr.find(qn("w:tblHeader")) is None:
        trPr.append(OxmlElement("w:tblHeader"))


def ensure_table_borders(table):
    tblPr = table._tbl.tblPr
    existing = tblPr.find(qn("w:tblBorders"))
    if existing is not None:
        return
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="4" w:space="0" w:color="404040"/>'
        '<w:left w:val="single" w:sz="4" w:space="0" w:color="404040"/>'
        '<w:bottom w:val="single" w:sz="4" w:space="0" w:color="404040"/>'
        '<w:right w:val="single" w:sz="4" w:space="0" w:color="404040"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
        "</w:tblBorders>"
    )
    tblPr.append(borders)


def drop_para(p):
    parent = p._p.getparent()
    if parent is not None:
        parent.remove(p._p)


def fill_weekly_block(doc, start_idx, end_idx, week_num, date_range, planned, completed, problem, root_cause, solution, to_drop):
    doc.paragraphs[start_idx].paragraph_format.page_break_before = True
    doc.paragraphs[start_idx].paragraph_format.space_before = Pt(0)
    p_week = doc.paragraphs[start_idx + 2]
    if "Week No.:" not in p_week.text:
        for k in range(start_idx, end_idx):
            if "Week No.:" in doc.paragraphs[k].text:
                p_week = doc.paragraphs[k]
                break
    p_week.text = ""
    r1 = p_week.add_run(f"Week No.: {week_num:02d}                                        ")
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(11)
    r1.bold = True
    r2 = p_week.add_run(f"Date: {date_range}")
    r2.font.name = "Times New Roman"
    r2.font.size = Pt(11)
    r2.bold = True

    headings = {}
    for k in range(start_idx, end_idx):
        t = doc.paragraphs[k].text.strip()
        if t in (
            "A. Work Planned",
            "B. Work Completed",
            "Problem identified",
            "Root cause",
            "Solution/Action required/taken",
            "Guide Signature: ___________",
        ):
            headings[t] = k

    def write_under(key, next_key, lines):
        i0 = headings[key] + 1
        i1 = headings[next_key]
        # Fill first len(lines) paragraphs; queue remaining unused blank lines for removal
        for offset, idx in enumerate(range(i0, i1)):
            p = doc.paragraphs[idx]
            strip_numbering(p)
            if offset < len(lines):
                set_para_text(p, lines[offset], size=10.0, space_before=1.5, space_after=1.5)
            else:
                p.text = ""
                to_drop.append(p)

    b_planned_end = "B. Work Completed"
    obs_idx = None
    for k in range(headings["B. Work Completed"] + 1, headings["Problem identified"]):
        if "Guide's Observations" in doc.paragraphs[k].text:
            obs_idx = k
            break
    write_under("A. Work Planned", b_planned_end, planned)
    for offset, idx in enumerate(range(headings["B. Work Completed"] + 1, obs_idx)):
        p = doc.paragraphs[idx]
        strip_numbering(p)
        if offset < len(completed):
            set_para_text(p, completed[offset], size=10.0, space_before=1.5, space_after=1.5)
        else:
            p.text = ""
            to_drop.append(p)
    write_under("Problem identified", "Root cause", problem)
    write_under("Root cause", "Solution/Action required/taken", root_cause)
    write_under("Solution/Action required/taken", "Guide Signature: ___________", solution)

    # Set clean signature line and drop trailing empty spacers between this week and next block
    sig_idx = headings["Guide Signature: ___________"]
    p_sig = doc.paragraphs[sig_idx]
    set_para_text(p_sig, "Guide Signature: _________________________", size=10.5, bold=True, space_before=14, space_after=0)
    for k in range(sig_idx + 1, end_idx):
        strip_numbering(doc.paragraphs[k])
        to_drop.append(doc.paragraphs[k])


def main():
    doc = docx.Document(SRC_DOCX)

    # 1. Cover / Metadata Section (P2 - P14)
    p2 = doc.paragraphs[2]
    p2.text = ""
    for lbl, val, nl in [
        ("Department: ", "Computer Engineering", "\n"),
        ("Academic Year: ", "2026-27", "\n"),
        ("Semester: ", "Sem - I", ""),
    ]:
        r_l = p2.add_run(lbl)
        r_l.font.name = "Times New Roman"; r_l.font.size = Pt(12); r_l.bold = True
        r_v = p2.add_run(val + nl)
        r_v.font.name = "Times New Roman"; r_v.font.size = Pt(12); r_v.bold = False

    set_label_value_para(doc.paragraphs[3], "Year, Class and Division: ", "Third Year (TY), Division F (Group: TY CSF-17)", size=12.0)
    set_label_value_para(doc.paragraphs[4], "Subject: ", "Engineering Design and Innovation (EDI) — ET3001", size=12.0)
    set_label_value_para(
        doc.paragraphs[5],
        "Project Title: ",
        "SmartAgri Advisor: Intelligent Crop Advisory & Leakage-Audited Leaf Disease Classification (Swin-Tiny & Grad-CAM)",
        size=12.0,
    )
    set_label_value_para(doc.paragraphs[6], "Project Area: ", "AI in Agriculture / Computer Vision & Deep Learning", size=12.0)

    # Group Members Table (Table 0: 6x6)
    t0 = doc.tables[0]
    ensure_table_borders(t0)
    prevent_row_split(t0)
    repeat_header_row(t0.rows[0])
    for j in range(6):
        set_cell_text(t0.rows[0].cells[j], t0.rows[0].cells[j].text.strip(), size=9.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg="E8EEF5")

    members = [
        ("1", "56", "12411456", "Aniket Santosh Khandare", "7350131869", "aniket.khandare24@vit.edu"),
        ("2", "68", "12413185", "Krishna Dinesh Khiraiya", "8605370252", "krishna.khiraiya24@vit.edu"),
        ("3", "71", "12414536", "Sairaj Ramesh Khot", "8530814334", "sairaj.khot24@vit.edu"),
        ("4", "72", "12411347", "Ritesh Vijay Khotale", "9284836490", "ritesh.khotale24@vit.edu"),
        ("-", "-", "-", "-", "-", "-"),
    ]
    for r_idx, row_vals in enumerate(members, start=1):
        for c_idx, val in enumerate(row_vals):
            align = WD_ALIGN_PARAGRAPH.CENTER if c_idx in (0, 1, 2, 4) else WD_ALIGN_PARAGRAPH.LEFT
            set_cell_text(t0.rows[r_idx].cells[c_idx], val, size=9.0, align=align)

    set_label_value_para(doc.paragraphs[10], "Guide Name: ", "Dr. Sangita Lade", size=12.0)
    set_label_value_para(doc.paragraphs[11], "Industry Mentor Name (if any): ", "Not Applicable (Industry Chart-Aligned Advisory)", size=12.0)
    set_label_value_para(doc.paragraphs[12], "Industry Name: ", "Vestige Agri", size=12.0)
    set_label_value_para(doc.paragraphs[13], "Start Date: ", "27/07/2026", size=12.0)
    set_label_value_para(doc.paragraphs[14], "Expected Completion Date: ", "11/12/2026", size=12.0)

    # 2. Weekly Project Logs (12 weeks)
    weeks_data = [
        (
            1, "27/07/2026 to 02/08/2026",
            [
                "• Study Vestige Agri printed organic product charts and farmer disease diagnosis challenges.",
                "• Conduct structured literature survey across 20 peer-reviewed plant disease & agronomy papers.",
                "• Finalize problem statement, measurable accuracy/latency targets, and team module ownership."
            ],
            [
                "• Completed 20-paper survey spreadsheet (SmartAgri_Literature_Survey_20Papers.xlsx).",
                "• Defined problem scope covering chilli, groundnut, soybean leaf diagnosis and weather/soil gating.",
                "• Assigned module roles: ML pipeline (Aniket), Django API, React web portal, Flutter mobile app."
            ],
            ["• Static fertilizer schedules cause incorrect spraying before rain or on imbalanced soils."],
            ["• Manual PDF charts lack leaf-level pathology screening and dynamic weather/NPK integration."],
            ["• Designed 4-tier architecture pairing CNN vision inference with OpenWeatherMap and soil NPK rules."]
        ),
        (
            2, "03/08/2026 to 09/08/2026",
            [
                "• Draft Software Requirements Specification (SRS), database schema, and microservice contracts.",
                "• Define API boundaries between Django gateway and Python ML inference service.",
                "• Set up shared Git repositories and development roadmap milestones."
            ],
            [
                "• Completed UML sequence diagrams, 8-app Django schema, and REST API payload contracts.",
                "• Authored SmartAgri_Development_Roadmap.md and zero-trust API key/JWT isolation spec.",
                "• Configured FastAPI /health and /predict schemas with multipart image upload support."
            ],
            ["• Exposing database credentials directly inside ML inference containers risks coupling and leaks."],
            ["• Monolithic endpoints mix DB persistence with heavy tensor inference dependencies."],
            ["• Isolated FastAPI ML service behind Django gateway using X-API-Key header and stateless JSON outputs."]
        ),
        (
            3, "10/08/2026 to 16/08/2026",
            [
                "• Source public crop leaf datasets for Chilli, Groundnut, Soybean, and PlantVillage baseline.",
                "• Build dataset loaders, verify class counts, and inspect raw folder structures and image quality.",
                "• Establish repeatable 70/15/15 train/val/test stratified splits on Kaggle."
            ],
            [
                "• Attached Mendeley Chilli (8,814 images, 6 classes), Karnataka Groundnut (3,058 raw), and Soybean.",
                "• Implemented PIL RGB conversion, 224x224 resize, and ImageNet mean/std normalization pipeline.",
                "• Verified class balance across targets and logged raw dataset distributions."
            ],
            ["• Severe class imbalance and low sample counts in multiple Soybean sub-folders (4 tiny classes)."],
            ["• Certain field classes had insufficient photos (< 30 samples) for stable CNN generalization."],
            ["• Excluded 4 under-represented Soybean classes and documented dataset provenance and counts."]
        ),
        (
            4, "24/08/2026 to 30/08/2026",
            [
                "• Implement two-stage MobileNetV2 transfer learning scripts on Kaggle T4 GPUs.",
                "• Evaluate baseline confusion matrices across Chilli, Groundnut, and Soybean.",
                "• Audit top-scoring Soybean classes for background artifacts or non-lesion cues."
            ],
            [
                "• Trained MobileNetV2 baselines: Chilli 98%, Groundnut 85–87%, and Soybean 79% preliminary accuracy.",
                "• Discovered shortcut learning: Soybean powdery mildew & southern blight had 100% black-felt color cards.",
                "• Purged the 2 shortcut-contaminated Soybean classes after observing suspicious 1.00 / 0.90 F1."
            ],
            ["• Model learned black background and plastic calibration cards instead of actual fungal leaf lesions."],
            ["• Dataset acquisition artifacts correlated 100% with specific disease class labels."],
            ["• Purged contaminated classes from training set and logged shortcut case study for deep audit."]
        ),
        (
            5, "31/08/2026 to 06/09/2026",
            [
                "• Export trained PyTorch MobileNetV2 checkpoints to self-contained ONNX format.",
                "• Implement OpenWeatherMap rain postponement logic and soil N/pH dosage adjustment engine.",
                "• Benchmark end-to-end CPU inference latency locally and stage Hugging Face ZeroGPU app."
            ],
            [
                "• Exported 8.74 MiB ONNX models; verified ~32.1 ms E2E CPU latency across Chilli, Groundnut, Soybean.",
                "• Implemented weather gating (delay 2 days if rain pop > 0.60) and soil N<40 (+0.10) / pH rules.",
                "• Initialized FastAPI + Gradio Hugging Face Space deployment for remote testing."
            ],
            ["• Initial Gradio/FastAPI combined mount failed on Hugging Face ZeroGPU static analyzer."],
            ["• HF ZeroGPU runtime requires pure Gradio entry point rather than mounted ASGI sub-apps."],
            ["• Separated app.py Gradio ZeroGPU entry point while keeping FastAPI backend/main.py for API mode."]
        ),
        (
            6, "07/09/2026 to 13/09/2026",
            [
                "• Integrate ML microservice calls into Django REST backend with resilient timeout handling.",
                "• Connect React admin portal and Flutter field-officer mobile client for live survey uploads.",
                "• Prepare Review 1 demonstration and FF 180 progress report."
            ],
            [
                "• Integrated Django MLServiceClient with custom JWT role routing for Admin, Officer, and Farmer.",
                "• Validated Flutter camera leaf capture and offline SQLite sync queue with local backend.",
                "• Tested end-to-end prediction flow ahead of Mid-Semester Review."
            ],
            ["• Cold starts on cloud Spaces occasionally exceed short synchronous HTTP API timeouts."],
            ["• ZeroGPU GPU container allocation incurs startup latency on first request after idle periods."],
            ["• Increased ML_SERVICE_TIMEOUT_SECONDS to 120s and added graceful failed-prediction fallback."]
        ),
        (
            7, "21/09/2026 to 27/09/2026",
            [
                "• Review Mid-Sem panel and external examiner feedback on confusion matrix & data hygiene.",
                "• Design systematic forensic audit plan for raw vs. pre-augmented agricultural archives.",
                "• Formulate rigorous multi-architecture, multi-seed experimental protocol."
            ],
            [
                "• Analyzed external critique flagging Early Leaf Spot vs. Healthy overlap and raw vs. pre-split doubts.",
                "• Scoped dedicated Groundnut v3 deep-dive comparing 10,360 pre-split images against 3,058 raw photos.",
                "• Built automated Kaggle CLI kernel workflow (k1_audit_smoke, k2_benchmark, k3_leakage)."
            ],
            ["• Random image-level splitting cannot prove absence of burst-shot or augmentation leakage."],
            ["• Visual near-duplicates across train/test artificially inflate reported classification accuracy."],
            ["• Designed perceptual dhash + ResNet50 cosine similarity clustering before StratifiedGroupKFold."]
        ),
        (
            8, "12/10/2026 to 18/10/2026",
            [
                "• Conduct Quality Engineering checks (Environment, Sustainability, Safety, Security, Ethics, Cost).",
                "• Execute SEC-01..10 security cases and SAF-01..08 safety validation scenarios.",
                "• Construct Six-Factor SDG Performance Matrix and NBA CO-PO-PSO correlation workbook."
            ],
            [
                "• Profiled runtime energy (~0.065 kWh, 34.8% CPU, 1.8 GB RAM) and completed SEC/SAF test logs.",
                "• Finalized evidence-backed SDG mapping excluding 6 non-applicable SDGs as Score 1.",
                "• Built CO-PO-PSO justification matrices in TY_CSF_17_SDG_CO_PO_PSO_Mapping.xlsx."
            ],
            ["• Over-claiming all 17 UN SDGs weakens technical credibility during engineering quality audit."],
            ["• Several SDGs lack direct measurable software or agronomic evidence in the project."],
            ["• Marked non-applicable SDGs explicitly as Not Directly Applicable and claimed only evidenced SDGs."]
        ),
        (
            9, "24/10/2026 to 30/10/2026",
            [
                "• Complete FF 180 Review 2 milestone documentation and guide signature packet.",
                "• Generate formatted 16-chapter EDI Project Report adhering to VIT Pune formatting guidelines.",
                "• Export verified PDF/XLSX deliverables for department mid/end submission."
            ],
            [
                "• Completed FF180 Review 2 (28/10/2026) and exported TY_F_17_EDI_Project_Report.pdf (18 pages).",
                "• Exported TY_CSF_17_SDG_CO_PO_PSO_Mapping.pdf/xlsx and FF180_SmartAgri_Advisor.pdf.",
                "• Attached Mendeley Groundnut v3 dataset (22p2vcbxfk.3) cleanly on Kaggle for deep audit."
            ],
            ["• Direct HTTP downloads from Mendeley API triggered HTTP 403 Forbidden during scripted fetch."],
            ["• CDN/anti-bot rules block automated Python requests lacking browser session headers."],
            ["• Uploaded verified dataset via Kaggle private dataset pipeline (nile9641/groundnut-leaf-v3-mendeley)."]
        ),
        (
            10, "23/11/2026 to 29/11/2026",
            [
                "• Execute Kernel 1 (k1_audit_smoke) integrity scan on 3,058 Raw_Data and 10,360 10k images.",
                "• Run Kernel 3 (k3_leakage) ResNet50 nearest-neighbor embedding similarity audit across 10k splits.",
                "• Measure 3-seed accuracy collapse between official pre-split and clustered clean folds."
            ],
            [
                "• Verified Raw_Data (3,058 uniform 1200x800 imgs, 0 corrupt, 0 MD5 dups, min blur > 15).",
                "• Exposed 10k split leakage: 87.4% train (6,915) & 98.8% test (2,421) have synthetic dr_ prefixes.",
                "• Proved 44.5% of 10k test imgs match train at cos >= 0.90; clean clustering drops MobileNetV2 -17.06 pp & ResNet50 -8.68 pp."
            ],
            ["• Official 10k test accuracy (96.55–98.06%) is heavily inflated by pre-split Keras augmentation leakage."],
            ["• Augmentation was applied prior to train/test partitioning, putting rotated siblings in both splits."],
            ["• Discarded 10k split as evaluation benchmark; enforced split-first group clustering & online train aug."]
        ),
        (
            11, "30/11/2026 to 06/12/2026",
            [
                "• Deduplicate Raw_Data via dhash <= 4 + ResNet50 cos >= 0.955 into clean_group splits.",
                "• Execute 39-run 5-architecture benchmark across 3 seeds on Kaggle Tesla T4 (k2_benchmark).",
                "• Evaluate Scratch vs. ImageNet, Focal/WCE loss, Temperature Scaling (ECE), and ONNX latency."
            ],
            [
                "• Grouped 177 burst near-duplicates (5.79%) into 2,941 leaf clusters, eliminating 106 leakage risks.",
                "• Benchmarked clean split (2,174 train / 442 val / 442 test): Swin-Tiny 92.38%, ConvNeXt+Focal 91.86% (0.027 ECE), EfficientNet-B0 87.71% (9.02 ms), MobileNetV2 85.97%, ResNet50 84.92%.",
                "• Quantified +13.04 pp / +8.68 pp ImageNet gains and verified border vs. center occlusion stability."
            ],
            ["• Confusion matrices across all 5 architectures showed lingering overlap between Early Leaf Spot & Healthy."],
            ["• Early-stage chlorosis lacks necrotic rings and resembles sunlit specular glare on dense field canopies."],
            ["• Applied Temperature Scaling (T_opt=1.91) and Grad-CAM visual attribution to audit boundary errors."]
        ),
        (
            12, "07/12/2026 to 11/12/2026",
            [
                "• Compile final 5-page IEEE conference manuscript with publication confusion & Pareto figures.",
                "• Streamline Hugging Face ZeroGPU Space into a pure Groundnut Swin-Tiny + Grad-CAM showcase.",
                "• Complete Student Project Log Book and verify live deployment end-to-end prior to ESE."
            ],
            [
                "• Authored Groundnut_IEEE_Research_Paper (.pdf/.docx/.tex) synthesizing all 51 Kaggle runs.",
                "• Cleared old multi-crop/weather modules from aniketkhandare/smartagri-ml-backend and deployed Swin-Tiny (55.1 MB FP16-stored, upcast FP32) + stage-3 14x14 Grad-CAM.",
                "• Verified live ZeroGPU endpoint on held-out test image (95.5% Late Leaf Spot + crisp lesion hotspots)."
            ],
            ["• Initial 110 MB Xet push stalled at 63%, and final-norm 7x7 Grad-CAM smeared background soil textures."],
            ["• Xet upload bridge stalled mid-stream; final LayerNorm tokens lacked tight spatial lesion precision."],
            ["• Switched to FP16 checkpoint (55.1 MB) with HF_HUB_DISABLE_XET=1 and hooked layers[-2].blocks[-1].norm1 (14x14)."]
        ),
    ]

    to_drop = []
    wk_starts = [i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "Weekly Project Log"]
    assert len(wk_starts) == 12, f"Expected 12 weekly logs, got {len(wk_starts)}"
    for idx_w, (wn, dr, pl, co, pr, rc, so) in enumerate(weeks_data):
        s_i = wk_starts[idx_w]
        e_i = wk_starts[idx_w + 1] if idx_w + 1 < 12 else 558
        fill_weekly_block(doc, s_i, e_i, wn, dr, pl, co, pr, rc, so, to_drop)

    # 3. Mid Semester Project Log (P558 - P584, Table 1 & Table 2)
    for k in range(555, 585):
        strip_numbering(doc.paragraphs[k])
    for k in (555, 556, 557, 559, 561, 563, 564, 566, 567, 568, 583, 584):
        to_drop.append(doc.paragraphs[k])
    doc.paragraphs[558].paragraph_format.page_break_before = True
    doc.paragraphs[558].paragraph_format.space_before = Pt(0)
    doc.paragraphs[558].paragraph_format.space_after = Pt(2)
    doc.paragraphs[562].paragraph_format.space_before = Pt(2)
    doc.paragraphs[562].paragraph_format.space_after = Pt(2)
    doc.paragraphs[565].paragraph_format.space_before = Pt(2)
    doc.paragraphs[565].paragraph_format.space_after = Pt(2)
    p560 = doc.paragraphs[560]
    p560.text = ""
    p560.paragraph_format.space_after = Pt(2)
    r = p560.add_run("Month No: 02                                                                            Date: 20/09/2026")
    r.font.name = "Times New Roman"; r.font.size = Pt(10.5); r.bold = True

    t1 = doc.tables[1]
    ensure_table_borders(t1); prevent_row_split(t1); repeat_header_row(t1.rows[0])
    set_cell_text(t1.rows[0].cells[0], "Activity", size=8.5, bold=True, bg="E8EEF5", pad_v=0.8)
    set_cell_text(t1.rows[0].cells[1], "Remark", size=8.5, bold=True, bg="E8EEF5", pad_v=0.8)
    mid_tech = [
        ("Requirement analysis", "Completed Vestige Agri stakeholder analysis, 20-paper literature matrix, and SRS."),
        ("Design", "Finalized 4-tier decoupled architecture (FastAPI ML, Django API, React web, Flutter app)."),
        ("Coding", "Implemented inference service, weather/soil fusion logic, JWT auth, and survey endpoints."),
        ("Dataset preparation", "Acquired Chilli, Groundnut, Soybean datasets; purged Soybean calibration-card shortcut classes."),
        ("Documentation", "Prepared FF180 Review 1 registration packet, architecture diagrams, and survey sheet."),
    ]
    for ri, (act, rem) in enumerate(mid_tech, start=1):
        set_cell_text(t1.rows[ri].cells[0], act, size=8.2, bold=True, pad_v=0.8)
        set_cell_text(t1.rows[ri].cells[1], rem, size=8.2, pad_v=0.8)

    t2 = doc.tables[2]
    ensure_table_borders(t2); prevent_row_split(t2); repeat_header_row(t2.rows[0])
    for j in range(3):
        set_cell_text(t2.rows[0].cells[j], t2.rows[0].cells[j].text.strip(), size=8.5, bold=True, bg="E8EEF5", pad_v=0.8)
    mid_qc = [
        ("Environment considered", "☑ Yes  ☐ No  ☐ N/A", "Lightweight 8.74 MB MobileNetV2 ONNX CPU execution planned."),
        ("Sustainability considered", "☑ Yes  ☐ No  ☐ N/A", "Organic bio-fertilizer recommendation minimizes chemical overload."),
        ("Safety considered", "☑ Yes  ☐ No  ☐ N/A", "Rain postponement rule (pop > 0.60) prevents chemical wash-off."),
        ("Security considered", "☑ Yes  ☐ No  ☐ N/A", "JWT RBAC + X-API-Key microservice boundary defined in SRS."),
        ("Ethics considered", "☑ Yes  ☐ No  ☐ N/A", "Purged shortcut calibration-card classes; attributed open datasets."),
        ("Cost considered", "☑ Yes  ☐ No  ☐ N/A", "Zero software license cost using open-source stack and Kaggle T4."),
        ("Testing performed", "☑ Yes  ☐ No", "Validated 3 MobileNetV2 ONNX baselines & Django/FastAPI endpoints."),
    ]
    for ri, (qp, chk, ev) in enumerate(mid_qc, start=1):
        set_cell_text(t2.rows[ri].cells[0], qp, size=8.2, bold=True, pad_v=0.8)
        set_cell_text(t2.rows[ri].cells[1], chk, size=8.2, align=WD_ALIGN_PARAGRAPH.CENTER, pad_v=0.8)
        set_cell_text(t2.rows[ri].cells[2], ev, size=8.2, pad_v=0.8)

    mid_sugg = [
        "1. Audit pre-split public datasets thoroughly to eliminate duplicate burst-shot and augmentation leakage.",
        "2. Benchmark modern CNN and Vision Transformer architectures beyond MobileNetV2 with multi-seed std.",
        "3. Characterize Early Leaf Spot vs. Healthy confusion using confusion matrices and Grad-CAM heatmaps.",
    ]
    doc.paragraphs[569].paragraph_format.space_before = Pt(3)
    doc.paragraphs[569].paragraph_format.space_after = Pt(1)
    for offset, idx in enumerate(range(570, 582)):
        if offset < len(mid_sugg):
            set_para_text(doc.paragraphs[idx], mid_sugg[offset], size=9.0, space_before=0.5, space_after=0.5)
        else:
            to_drop.append(doc.paragraphs[idx])
    set_para_text(doc.paragraphs[582], "Guide Signature: _________________________", size=10.0, bold=True, space_before=6, space_after=0)

    # 4. End Semester Project Log (P585 - P610, Table 3 & Table 4)
    for k in range(585, 611):
        strip_numbering(doc.paragraphs[k])
    for k in (586, 588, 590, 591, 593, 594, 595, 610):
        to_drop.append(doc.paragraphs[k])
    doc.paragraphs[585].paragraph_format.page_break_before = True
    doc.paragraphs[585].paragraph_format.space_before = Pt(0)
    doc.paragraphs[585].paragraph_format.space_after = Pt(2)
    doc.paragraphs[589].paragraph_format.space_before = Pt(2)
    doc.paragraphs[589].paragraph_format.space_after = Pt(2)
    doc.paragraphs[592].paragraph_format.space_before = Pt(2)
    doc.paragraphs[592].paragraph_format.space_after = Pt(2)
    p587 = doc.paragraphs[587]
    p587.text = ""
    p587.paragraph_format.space_after = Pt(2)
    r = p587.add_run("Month No: 05                                                                            Date: 11/12/2026")
    r.font.name = "Times New Roman"; r.font.size = Pt(10.5); r.bold = True

    t3 = doc.tables[3]
    ensure_table_borders(t3); prevent_row_split(t3); repeat_header_row(t3.rows[0])
    set_cell_text(t3.rows[0].cells[0], "Activity", size=8.5, bold=True, bg="E8EEF5", pad_v=0.8)
    set_cell_text(t3.rows[0].cells[1], "Remark", size=8.5, bold=True, bg="E8EEF5", pad_v=0.8)
    end_tech = [
        ("Requirement analysis", "Verified all end-to-end SmartAgri requirements and post-review audit criteria."),
        ("Design", "Streamlined HF ZeroGPU Space for pure Groundnut classification + stage-3 14x14 Grad-CAM."),
        ("Coding", "Completed Kaggle K1–K3 automated kernels (51 runs) & live Gradio Space app.py."),
        ("Dataset preparation", "Exposed 10k dr_ leakage (-17.06 pp); clustered 3,058 Raw_Data into 2,941 clean leaf groups."),
        ("Model development", "Swin-Tiny 92.38% (92.99% s0), ConvNeXt+Focal 91.86% (0.027 ECE), EfficientNet-B0 87.71%."),
        ("Testing", "Verified calibration (T_opt=1.91), ONNX CPU latency (9.02 ms EffNet), SEC/SAF & live HF API."),
        ("Documentation", "Delivered 16-ch EDI report, SDG/CO-PO-PSO workbook, FF180, IEEE paper, & Log Book."),
    ]
    for ri, (act, rem) in enumerate(end_tech, start=1):
        set_cell_text(t3.rows[ri].cells[0], act, size=8.2, bold=True, pad_v=0.8)
        set_cell_text(t3.rows[ri].cells[1], rem, size=8.2, pad_v=0.8)

    t4 = doc.tables[4]
    ensure_table_borders(t4); prevent_row_split(t4); repeat_header_row(t4.rows[0])
    for j in range(3):
        set_cell_text(t4.rows[0].cells[j], t4.rows[0].cells[j].text.strip(), size=8.5, bold=True, bg="E8EEF5", pad_v=0.8)
    end_qc = [
        ("Environment considered", "☑ Yes  ☐ No  ☐ N/A", "0.065 kWh training footprint; 9.02 ms / 15.29 MB EfficientNet-B0 ONNX CPU option."),
        ("Sustainability considered", "☑ Yes  ☐ No  ☐ N/A", "Supports precision intervention cutting blanket pesticide sprays and water runoff."),
        ("Safety considered", "☑ Yes  ☐ No  ☐ N/A", "6/6 SAF checks passed; T=1.91 temperature scaling lowers ECE to 0.0382."),
        ("Security considered", "☑ Yes  ☐ No  ☐ N/A", "7/7 SEC checks passed; weights_only checkpoint loading and secret isolation."),
        ("Ethics considered", "☑ Yes  ☐ No  ☐ N/A", "Full audit disclosure of 10k dr_ leakage and Early Leaf Spot boundary errors."),
        ("Cost considered", "☑ Yes  ☐ No  ☐ N/A", "Actual cost INR 500 vs. INR 1,04,000 est. using Kaggle T4 & HF ZeroGPU."),
        ("Testing performed", "☑ Yes  ☐ No", "51 Kaggle GPU runs (3 seeds), local ONNX timing, & live HF Space /predict test."),
    ]
    for ri, (qp, chk, ev) in enumerate(end_qc, start=1):
        set_cell_text(t4.rows[ri].cells[0], qp, size=8.2, bold=True, pad_v=0.8)
        set_cell_text(t4.rows[ri].cells[1], chk, size=8.2, align=WD_ALIGN_PARAGRAPH.CENTER, pad_v=0.8)
        set_cell_text(t4.rows[ri].cells[2], ev, size=8.2, pad_v=0.8)

    end_sugg = [
        "1. Present both the leak-free Swin-Tiny (92.38%) benchmark and the 10k dr_ leakage proof (-17.06 pp).",
        "2. Demonstrate live Swin-Tiny disease prediction and 14x14 Grad-CAM lesion localization on Hugging Face.",
        "3. State geographic scope limitation (Karnataka Mendeley v3) clearly alongside cross-regional future work.",
    ]
    doc.paragraphs[596].paragraph_format.space_before = Pt(3)
    doc.paragraphs[596].paragraph_format.space_after = Pt(1)
    for offset, idx in enumerate(range(597, 609)):
        if offset < len(end_sugg):
            set_para_text(doc.paragraphs[idx], end_sugg[offset], size=9.0, space_before=0.5, space_after=0.5)
        else:
            to_drop.append(doc.paragraphs[idx])
    set_para_text(doc.paragraphs[609], "Guide Signature: _________________________", size=10.0, bold=True, space_before=6, space_after=0)

    # 5. Project Completion Log (P611 - P649, Tables 5..12)
    doc.paragraphs[611].paragraph_format.page_break_before = True
    doc.paragraphs[611].paragraph_format.space_before = Pt(0)
    for k_h in (621, 622, 626, 627, 628, 638, 640, 644):
        doc.paragraphs[k_h].paragraph_format.keep_with_next = True
    p613 = doc.paragraphs[613]
    p613.text = ""
    r = p613.add_run("Project Start Date: 27/07/2026                                  Project Completion Date: 11/12/2026")
    r.font.name = "Times New Roman"; r.font.size = Pt(11); r.bold = True

    set_label_value_para(doc.paragraphs[616], "Resource consumption: ", "CPU avg 34.8%, RAM 1.8 GB, GPU 72.4% (T4 training); 55.1 MB FP16-stored Swin-Tiny / 15.29 MB EfficientNet-B0 ONNX.", size=10.5, space_after=2)
    set_label_value_para(doc.paragraphs[617], "Energy efficiency: ", "~0.065 kWh training footprint per crop; 9.02 ms (EfficientNet-B0) & 32.17 ms E2E ONNX CPU latency without cloud GPU dependency.", size=10.5, space_after=2)
    set_label_value_para(doc.paragraphs[618], "Scalability: ", "Stateless FastAPI/Gradio inference containers and Django/PostgreSQL microservices scale horizontally across field regions.", size=10.5, space_after=2)
    set_label_value_para(doc.paragraphs[619], "Reusability: ", "Modular Kaggle evaluation harness (dhash + embedding deduplication, 5-arch 3-seed training) and ONNX/PyTorch weights.", size=10.5, space_after=2)
    set_label_value_para(doc.paragraphs[620], "Environmental impact: ", "Precision disease diagnosis and rain-gated organic schedules cut unnecessary chemical spraying and aquifer leaching.", size=10.5, space_after=4)

    # Table 5: Maintenance Plan (10x3 -> 9 data rows)
    t5 = doc.tables[5]
    ensure_table_borders(t5); prevent_row_split(t5); repeat_header_row(t5.rows[0])
    for j in range(3):
        set_cell_text(t5.rows[0].cells[j], t5.rows[0].cells[j].text.strip(), size=9.5, bold=True, bg="E8EEF5")
    maint_rows = [
        ("FastAPI / Gradio App", "Patch dependencies, validate ZeroGPU startup logs, and rotate API keys.", "Monthly"),
        ("ML Model Checkpoints", "Evaluate drift against field images and verify temperature scaling (T=1.91).", "Quarterly"),
        ("Dataset Hygiene Pipeline", "Re-run dhash & embedding deduplication before adding regional crop photos.", "Per Dataset Update"),
        ("Django Backend & DB", "Backup SQLite/PostgreSQL dumps, vacuum indexes, and audit migrations.", "Weekly / Monthly"),
        ("Security & Auth Controls", "Refresh JWT signing secrets, enforce payload size/MIME checks, & audit logs.", "Monthly"),
        ("Performance & Latency", "Benchmark ONNX CPU inference latency, memory spikes, and endpoint health.", "Monthly"),
        ("Infrastructure & Cloud", "Verify Hugging Face Space runtime uptime, Git LFS weights, & API quotas.", "Quarterly"),
        ("Frontend / Mobile UI", "Incorporate survey officer feedback across Flutter & React portals.", "Half-Yearly"),
        ("Documentation & Papers", "Update README, Swagger docs, and cross-regional validation appendices.", "Per Major Release"),
    ]
    for ri, (comp, act, freq) in enumerate(maint_rows, start=1):
        set_cell_text(t5.rows[ri].cells[0], comp, size=9.0, bold=True)
        set_cell_text(t5.rows[ri].cells[1], act, size=9.0)
        set_cell_text(t5.rows[ri].cells[2], freq, size=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)

    # Table 6: Security Check (8x3 -> 7 data rows)
    t6 = doc.tables[6]
    ensure_table_borders(t6); prevent_row_split(t6); repeat_header_row(t6.rows[0])
    for j in range(3):
        set_cell_text(t6.rows[0].cells[j], t6.rows[0].cells[j].text.strip(), size=9.5, bold=True, bg="E8EEF5")
    sec_rows = [
        ("SEC-01: Authentication & RBAC", "☑ Passed", "JWT role claims (Admin/Officer/Farmer) and X-API-Key verified."),
        ("SEC-02: Invalid / Empty File Upload", "☑ Passed", "PIL image validation & Gradio None guard reject corrupted or non-image inputs."),
        ("SEC-03: Checkpoint Deserialization", "☑ Passed", "torch.load(..., weights_only=True) prevents arbitrary pickle code execution."),
        ("SEC-04: Secret & Token Isolation", "☑ Passed", ".env and API tokens excluded via .gitignore; never committed or logged."),
        ("SEC-05: SQLi / XSS Protection", "☑ Passed", "Django ORM parameterization & sanitized Gradio text/label outputs verified."),
        ("SEC-06: Oversized Payload Guard", "☑ Passed", "Image upload bounds and preprocessing resize to 256px prevent OOM DoS."),
        ("SEC-07: Error Information Hiding", "☑ Passed", "Django MLServiceClient logs failures safely without leaking stack traces."),
    ]
    for ri, (chk, st, ev) in enumerate(sec_rows, start=1):
        set_cell_text(t6.rows[ri].cells[0], chk, size=9.0, bold=True)
        set_cell_text(t6.rows[ri].cells[1], st, size=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(t6.rows[ri].cells[2], ev, size=9.0)

    # Table 7: Safety Check (7x3 -> 6 data rows)
    t7 = doc.tables[7]
    ensure_table_borders(t7); prevent_row_split(t7); repeat_header_row(t7.rows[0])
    for j in range(3):
        set_cell_text(t7.rows[0].cells[j], t7.rows[0].cells[j].text.strip(), size=9.5, bold=True, bg="E8EEF5")
    saf_rows = [
        ("SAF-01: Confidence Calibration", "☑ Passed", "Temperature scaling (T=1.91) reduces Swin-Tiny ECE from 0.0521 to 0.0382."),
        ("SAF-02: Visual Lesion Verification", "☑ Passed", "Stage-3 14x14 Grad-CAM overlays verify attention hits real leaf lesions."),
        ("SAF-03: Early Leaf Spot Boundary", "☑ Passed", "Ambiguous ELS vs. Healthy samples flagged with top-5 probability bars."),
        ("SAF-04: Rain Wash-Off Prevention", "☑ Passed", "OpenWeatherMap pop > 0.60 automatically schedules delay_2_days safety flag."),
        ("SAF-05: Organic Dosage Bounding", "☑ Passed", "Soil rule engine constrains N/pH dosage multiplier to safe agronomic bounds."),
        ("SAF-06: Non-Destructive Review", "☑ Passed", "Survey officer human-in-the-loop oversight required prior to treatment."),
    ]
    for ri, (chk, st, ev) in enumerate(saf_rows, start=1):
        set_cell_text(t7.rows[ri].cells[0], chk, size=9.0, bold=True)
        set_cell_text(t7.rows[ri].cells[1], st, size=9.0, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(t7.rows[ri].cells[2], ev, size=9.0)

    # Table 8: Ethics & Privacy Log (11x3 -> 10 data rows; R1..R7 pre-labeled, R8..R10 empty)
    t8 = doc.tables[8]
    ensure_table_borders(t8); prevent_row_split(t8); repeat_header_row(t8.rows[0])
    for j in range(3):
        set_cell_text(t8.rows[0].cells[j], t8.rows[0].cells[j].text.strip(), size=9.5, bold=True, bg="E8EEF5")
    ethics_rows = [
        ("Is user consent required?", "Yes", "Farmers/officers consent cleanly before uploading field imagery and soil values."),
        ("Is personal data collected?", "Yes (Minimal)", "Only role-scoped survey records in Django; HF ZeroGPU Space stores zero user PII."),
        ("Is sensitive data collected?", "No", "No financial, biometric, or Aadhaar/government ID data collected or processed."),
        ("Is data anonymized?", "Yes", "Public Mendeley/Kaggle benchmarks lack PII; EXIF metadata stripped cleanly."),
        ("Are copyright issues addressed?", "Yes", "Public agricultural datasets (Mendeley DOI: 10.17632/22p2vcbxfk.3) cited strictly."),
        ("Are software licenses documented?", "Yes", "Open-source PyTorch, timm, ONNX, Gradio, FastAPI, Django & React licenses verified."),
        ("Is plagiarism checked?", "Yes", "All code, IEEE manuscript prose, and 51 Kaggle experiments written originally."),
        ("Is AI uncertainty disclosed?", "Yes", "Gradio Space displays calibrated class probabilities (T=1.91) alongside top label."),
        ("Are shortcut biases audited?", "Yes", "Purged Soybean calibration-card classes & exposed 10k dr_ pre-split leakage (-17.06 pp)."),
        ("Is human oversight maintained?", "Yes", "Advisory outputs serve as decision support verified by field survey officers."),
    ]
    for ri, (q, ans, ev) in enumerate(ethics_rows, start=1):
        set_cell_text(t8.rows[ri].cells[0], q, size=8.8, bold=True)
        set_cell_text(t8.rows[ri].cells[1], ans, size=8.8, align=WD_ALIGN_PARAGRAPH.CENTER)
        set_cell_text(t8.rows[ri].cells[2], ev, size=8.8)

    # Table 9: Cost Analysis (9x3 -> 7 component rows + Total row)
    t9 = doc.tables[9]
    ensure_table_borders(t9); prevent_row_split(t9); repeat_header_row(t9.rows[0])
    for j in range(3):
        set_cell_text(t9.rows[0].cells[j], t9.rows[0].cells[j].text.strip(), size=9.5, bold=True, bg="E8EEF5")
    cost_rows = [
        ("Hardware Workstations (Student Laptops / Lab)", "INR 45,000", "INR 0 (Reused existing hardware)"),
        ("GPU Training Compute (Kaggle Tesla T4 — 51 runs)", "INR 15,000", "INR 0 (Kaggle free weekly GPU quota)"),
        ("Software Libraries (PyTorch, timm, ONNX, Django)", "INR 15,000", "INR 0 (100% open-source licenses)"),
        ("Cloud ML Hosting (Hugging Face ZeroGPU Space)", "INR 8,000", "INR 0 (Free HF Space zero-a10g tier)"),
        ("Dataset Access & Annotation Audit", "INR 5,000", "INR 0 (Open-access Mendeley / Kaggle)"),
        ("Engineering & Research Effort (4-student team)", "INR 12,000", "INR 0 (Academic EDI project work)"),
        ("Local Testing, Domain & Print Documentation", "INR 4,000", "INR 500 (Actual printing/binding)"),
        ("Total", "INR 1,04,000", "INR 500"),
    ]
    for ri, (comp, est, act) in enumerate(cost_rows, start=1):
        is_tot = comp == "Total"
        bg = "E8EEF5" if is_tot else None
        set_cell_text(t9.rows[ri].cells[0], comp, size=9.0, bold=True, bg=bg)
        set_cell_text(t9.rows[ri].cells[1], est, size=9.0, bold=is_tot, align=WD_ALIGN_PARAGRAPH.CENTER, bg=bg)
        set_cell_text(t9.rows[ri].cells[2], act, size=9.0, bold=is_tot, align=WD_ALIGN_PARAGRAPH.CENTER, bg=bg)

    set_label_value_para(
        doc.paragraphs[629],
        "Cost-saving strategy: ",
        "Eliminated cloud GPU billing, software licensing fees, and dedicated server rentals by training 51 Kaggle experiments on free T4 quota, compressing the deployed Swin-Tiny checkpoint to 55.1 MB FP16 for free Hugging Face ZeroGPU hosting, and offering an 8.91–9.02 ms ONNX CPU option for zero-cost commodity deployment.",
        size=10.5,
        space_after=4,
    )
    for idx in (630, 631, 632):
        doc.paragraphs[idx].text = ""

    # Table 10: Detailed SDG mapping (19x7 -> remove duplicate manual header Row 7; tblHeader repeats Row 0 cleanly)
    t10 = doc.tables[10]
    t10._tbl.remove(t10.rows[7]._tr)
    ensure_table_borders(t10); prevent_row_split(t10); repeat_header_row(t10.rows[0])
    for j in range(7):
        set_cell_text(t10.rows[0].cells[j], t10.rows[0].cells[j].text.strip(), size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg="E8EEF5")

    sdg_detail_map = {
        "SDG 1": ("Lowers input costs & protects soil", "Safeguards smallholder crop yield", "Cuts blight loss via early detection", "Protects survey farm profiles", "Equitable free AI access", "Saves 20–30% spray cost"),
        "SDG 2": ("Boosts yield via organic schedules", "Sustains groundnut, chilli, soybean", "Flags severe fungal/rust outbreaks", "Strengthens crop resilience", "Fair open diagnostic tooling", "Prevents pre-harvest waste"),
        "SDG 3": ("Replaces synthetic agrochemicals", "Cuts toxic runoff to water sources", "Reduces farmer chemical inhalation", "Supports safer harvests", "Farmer health prioritized", "Lowers toxicity health bills"),
        "SDG 4": ("Digital eco-farming education", "Open disease & Grad-CAM visual aid", "Clear organic usage guidance", "Safe digital learning portal", "Open IEEE paper & GitHub code", "Zero-cost educational access"),
        "SDG 5": ("Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable"),
        "SDG 6": ("Cuts pesticide/nitrate leaching", "Protects rural aquatic balance", "Preserves rural groundwater safety", "Weather gating prevents runoff", "Duty to avoid water pollution", "Avoids water remediation cost"),
        "SDG 7": ("Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable"),
        "SDG 8": ("Supports viable organic agriculture", "Boosts field officer efficiency", "Safer spray scheduling workflows", "Role-isolated officer dashboard", "Augments rather than replaces", "Raises net farmer margins"),
        "SDG 9": ("Efficient 9ms ONNX / 55MB Swin", "Modular microservice + HF Space", "Calibrated probs + Grad-CAM", "JWT, API key, weights_only", "Rigorous leakage-audited AI", "Open-source zero license fee"),
        "SDG 10": ("Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable"),
        "SDG 11": ("Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable"),
        "SDG 12": ("Replaces blanket spraying", "Bio-fertilizer nutrient cycling", "Soil-bounded organic dosages", "Auditable survey history", "Eliminates biased sales advice", "Cuts fertilizer overspending"),
        "SDG 13": ("Rain-gated spray cuts wash-off", "Monsoon-adaptive crop timing", "Early warning during wet spells", "Offline mobile sync resilience", "Transparent footprint tracking", "Prevents rained-out loss"),
        "SDG 14": ("Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable"),
        "SDG 15": ("Preserves soil microbiome health", "Prevents chemical soil degradation", "Protects pollinators & soil fauna", "Sustains arable farmland fertility", "Ecological stewardship", "Avoids soil reclamation cost"),
        "SDG 16": ("Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable", "Not Directly Applicable"),
        "SDG 17": ("Multi-stakeholder agri linkage", "VIT Pune & Vestige Agri synergy", "Shared safety dosage protocols", "Controlled research data share", "Proper dataset ROI & attribution", "Shared open-source & Space"),
    }
    for ri in range(1, len(t10.rows)):
        key = t10.rows[ri].cells[0].text.strip()
        vals = sdg_detail_map[key]
        is_na = vals[0] == "Not Directly Applicable"
        bg = "F5F5F5" if is_na else None
        set_cell_text(t10.rows[ri].cells[0], key, size=8.0, bold=not is_na, bg=bg)
        for ci, v in enumerate(vals, start=1):
            set_cell_text(
                t10.rows[ri].cells[ci],
                v,
                size=7.8,
                italic=is_na,
                color=RGBColor(140, 60, 60) if is_na else None,
                align=WD_ALIGN_PARAGRAPH.CENTER if is_na else WD_ALIGN_PARAGRAPH.LEFT,
                bg=bg,
            )

    # Table 11: SDG Performance Matrix (18x8 -> 17 data rows)
    t11 = doc.tables[11]
    ensure_table_borders(t11); prevent_row_split(t11); repeat_header_row(t11.rows[0])
    for j in range(8):
        set_cell_text(t11.rows[0].cells[j], t11.rows[0].cells[j].text.strip(), size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg="E8EEF5")

    sdg_scores = [
        ("SDG 1 – No Poverty", (4, 5, 4, 4, 5, 5), True),
        ("SDG 2 – Zero Hunger", (5, 5, 5, 5, 5, 5), True),
        ("SDG 3 – Good Health & Well-being", (5, 5, 5, 4, 5, 4), True),
        ("SDG 4 – Quality Education", (3, 4, 3, 4, 5, 4), False),
        ("SDG 5 – Gender Equality", (1, 1, 1, 1, 1, 1), False),
        ("SDG 6 – Clean Water & Sanitation", (5, 4, 4, 4, 4, 4), True),
        ("SDG 7 – Affordable & Clean Energy", (1, 1, 1, 1, 1, 1), False),
        ("SDG 8 – Decent Work & Economic Growth", (4, 5, 5, 4, 5, 5), True),
        ("SDG 9 – Industry, Innovation & Infrastructure", (4, 5, 4, 5, 5, 5), True),
        ("SDG 10 – Reduced Inequalities", (1, 1, 1, 1, 1, 1), False),
        ("SDG 11 – Sustainable Cities & Communities", (1, 1, 1, 1, 1, 1), False),
        ("SDG 12 – Responsible Consumption & Production", (5, 5, 5, 4, 5, 5), True),
        ("SDG 13 – Climate Action", (5, 5, 4, 4, 4, 4), True),
        ("SDG 14 – Life Below Water", (1, 1, 1, 1, 1, 1), False),
        ("SDG 15 – Life on Land", (5, 5, 5, 4, 5, 4), True),
        ("SDG 16 – Peace, Justice & Strong Institutions", (1, 1, 1, 1, 1, 1), False),
        ("SDG 17 – Partnerships for the Goals", (4, 5, 4, 4, 5, 4), True),
    ]
    for ri, (name, sc, claimed) in enumerate(sdg_scores, start=1):
        avg = sum(sc) / len(sc)
        bg = "EEF6EC" if claimed else ("F5F5F5" if sc[0] == 1 else None)
        set_cell_text(t11.rows[ri].cells[0], name, size=8.0, bold=claimed, bg=bg)
        for ci, val in enumerate(sc, start=1):
            set_cell_text(t11.rows[ri].cells[ci], str(val), size=8.5, bold=claimed, align=WD_ALIGN_PARAGRAPH.CENTER, bg=bg)
        set_cell_text(t11.rows[ri].cells[7], f"{avg:.2f}", size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg=bg)

    # Table 12: SDG Claim Performance Matrix (11x8 -> 10 claimed SDGs matching Ch. 11 of EDI Report)
    t12 = doc.tables[12]
    ensure_table_borders(t12); prevent_row_split(t12); repeat_header_row(t12.rows[0])
    for j in range(8):
        set_cell_text(t12.rows[0].cells[j], t12.rows[0].cells[j].text.strip(), size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg="E8EEF5")

    claimed_rows = [(n, sc) for (n, sc, claimed) in sdg_scores if claimed]
    assert len(claimed_rows) == 10, f"Expected 10 claimed SDGs, got {len(claimed_rows)}"
    for ri, (name, sc) in enumerate(claimed_rows, start=1):
        avg = sum(sc) / len(sc)
        set_cell_text(t12.rows[ri].cells[0], name, size=8.0, bold=True, bg="EEF6EC")
        for ci, val in enumerate(sc, start=1):
            set_cell_text(t12.rows[ri].cells[ci], str(val), size=8.5, align=WD_ALIGN_PARAGRAPH.CENTER, bg="EEF6EC")
        set_cell_text(t12.rows[ri].cells[7], f"{avg:.2f}", size=8.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, bg="EEF6EC")

    # Conclusion (P648 + P649) — clear stray blank spacers and keep heading with body text
    for idx in (15, 16, 610, 623, 624, 625, 639, 641, 642, 643, 645, 646, 647):
        strip_numbering(doc.paragraphs[idx])
        to_drop.append(doc.paragraphs[idx])
    set_para_text(doc.paragraphs[648], "Conclusion:", size=11.0, bold=True, space_before=6, space_after=2, keep_with_next=True)
    set_para_text(
        doc.paragraphs[649],
        "Over 12 structured weeks (27/07/2026 to 11/12/2026), Group TY CSF-17 engineered the SmartAgri Advisor ecosystem (FastAPI, Django REST, React, Flutter) and resolved critical ML evaluation integrity risks through rigorous dataset forensics. Auditing Mendeley Groundnut v3 exposed 87.4% train and 98.8% test dr_ pre-split augmentation leakage that inflated accuracy by +17.06 pp (MobileNetV2) and +8.68 pp (ResNet50). Using perceptual dhash and ResNet50 cosine clustering (2,941 leaf groups across 3,058 raw images), a 5-model 3-seed benchmark established Swin-Tiny (92.38% accuracy, 94.14% Macro-F1), ConvNeXt-Tiny + Focal (91.86%, 0.027 ECE), and EfficientNet-B0 (87.71% at 9.02 ms ONNX CPU) as reliable production options. The completed deliverables include the 16-chapter EDI report, SDG/CO-PO-PSO matrices, 5-page IEEE manuscript, and a live standalone Groundnut Swin-Tiny + stage-3 14x14 Grad-CAM Hugging Face ZeroGPU deployment (aniketkhandare-smartagri-ml-backend.hf.space).",
        size=10.5,
        space_after=6,
    )

    for p in to_drop:
        drop_para(p)

    doc.save(OUT_DOCX)
    shutil.copy2(OUT_DOCX, MIRROR_DOCX)
    print("Saved DOCX:", OUT_DOCX, "and mirrored to", MIRROR_DOCX)

    # Export PDF via Word COM
    pythoncom.CoInitialize()
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc_com = word.Documents.Open(os.path.abspath(OUT_DOCX))
        doc_com.SaveAs(os.path.abspath(OUT_PDF), FileFormat=17)
        doc_com.Close()
        word.Quit()
        shutil.copy2(OUT_PDF, MIRROR_PDF)
        print("Exported PDF:", OUT_PDF, "and mirrored to", MIRROR_PDF)
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
