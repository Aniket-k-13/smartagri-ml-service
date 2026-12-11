import os
import io
import glob
import shutil
import pythoncom
import win32com.client
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

BASE_DIR = r"C:\Users\anike\Desktop\EDI SEM-5"
RAPPER_DIR = os.path.join(BASE_DIR, "ML-Rapper")
DL_DIR = os.path.join(os.environ["USERPROFILE"], "Downloads")
TEMPLATE_PPTX = os.path.join(DL_DIR, "Presentation2.pptx")
OUT_PPTX = os.path.join(BASE_DIR, "SmartAgri_Advisor_Final_Presentation.pptx")
OUT_PDF = os.path.join(BASE_DIR, "SmartAgri_Advisor_Final_Presentation.pdf")

SCRATCH = r"C:\Users\anike\.gemini\antigravity\brain\8b001632-0523-438a-929f-8bb198e2d5d0\scratch"
OLD_IMGS = os.path.join(SCRATCH, "old_ppt_imgs")

NAVY = RGBColor(15, 39, 68)
BLUE_HDR = RGBColor(31, 78, 120)
VIT_BLUE = RGBColor(27, 161, 242)   # Matches Presentation2 banner blue
ACCENT_GREEN = RGBColor(27, 122, 66)
DARK_TXT = RGBColor(30, 35, 42)
MUTED_TXT = RGBColor(90, 98, 110)
CARD_BG = RGBColor(244, 247, 251)
CARD_BORDER = RGBColor(205, 218, 232)
ALT_ROW = RGBColor(237, 243, 249)
WHITE = RGBColor(255, 255, 255)


def extract_template_logos():
    prs_tpl = Presentation(TEMPLATE_PPTX)
    s1 = prs_tpl.slides[0]
    logo_small_bytes = None
    logo_center_bytes = None
    for sh in s1.shapes:
        if sh.shape_type == 13:
            if abs(sh.left.inches) < 0.1 and abs(sh.top.inches) < 0.1 and sh.width.inches < 1.2:
                logo_small_bytes = sh.image.blob
            elif 4.5 < sh.left.inches < 7.0 and 2.5 < sh.top.inches < 4.0:
                logo_center_bytes = sh.image.blob
    if not logo_small_bytes:
        with open(os.path.join(BASE_DIR, "vit_logo_2.png"), "rb") as f:
            logo_small_bytes = f.read()
    if not logo_center_bytes:
        with open(os.path.join(BASE_DIR, "vit_logo_1.png"), "rb") as f:
            logo_center_bytes = f.read()
    return logo_small_bytes, logo_center_bytes


def clear_all_slides(prs):
    sldIdLst = prs.slides._sldIdLst
    for sldId in list(sldIdLst):
        rId = sldId.rId
        prs.part.drop_rel(rId)
        sldIdLst.remove(sldId)


def add_blank_slide(prs):
    blank_layout = prs.slide_layouts[6]
    sl = prs.slides.add_slide(blank_layout)
    return sl


def add_chrome(sl, logo_small_bytes, title_text, slide_num, total_slides=13):
    # Top-left VIT logo matching Presentation2 position
    sl.shapes.add_picture(io.BytesIO(logo_small_bytes), Inches(0.08), Inches(0.06), width=Inches(0.76))

    # Slide title (Times New Roman 26pt bold)
    tb = sl.shapes.add_textbox(Inches(0.95), Inches(0.14), Inches(11.95), Inches(0.65))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title_text
    r.font.name = "Times New Roman"
    r.font.size = Pt(25)
    r.font.bold = True
    r.font.color.rgb = NAVY

    # Thin divider rule
    rule = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.95), Inches(0.84), Inches(12.05), Inches(0.025))
    rule.fill.solid()
    rule.fill.fore_color.rgb = VIT_BLUE
    rule.line.fill.background()

    # Bottom VIT Computer Engineering banner (exact Presentation2 footer height/position)
    bar = sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(7.14), Inches(13.333), Inches(0.36))
    bar.fill.solid()
    bar.fill.fore_color.rgb = VIT_BLUE
    bar.line.fill.background()

    tf_b = bar.text_frame
    tf_b.margin_left = Inches(0.5)
    tf_b.margin_right = Inches(0.5)
    tf_b.vertical_anchor = MSO_ANCHOR.MIDDLE
    pb = tf_b.paragraphs[0]
    pb.alignment = PP_ALIGN.CENTER
    rb = pb.add_run()
    rb.text = "Department of Computer Engineering, Vishwakarma Institute of Technology (VIT), Pune"
    rb.font.name = "Times New Roman"
    rb.font.size = Pt(13)
    rb.font.bold = True
    rb.font.color.rgb = RGBColor(10, 20, 35)

    # Slide number pill right-aligned inside footer bar
    sn = sl.shapes.add_textbox(Inches(12.1), Inches(7.15), Inches(1.1), Inches(0.34))
    tfs = sn.text_frame
    tfs.vertical_anchor = MSO_ANCHOR.MIDDLE
    ps = tfs.paragraphs[0]
    ps.alignment = PP_ALIGN.RIGHT
    rs = ps.add_run()
    rs.text = f"{slide_num} / {total_slides}"
    rs.font.name = "Times New Roman"
    rs.font.size = Pt(11.5)
    rs.font.bold = True
    rs.font.color.rgb = RGBColor(10, 20, 35)


def add_card(sl, left, top, width, height, title=None, bullets=None, fill=CARD_BG, border=CARD_BORDER, title_color=BLUE_HDR, font_pt=12.5, title_pt=14.5):
    box = sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.adjustments[0] = 0.03
    box.fill.solid()
    box.fill.fore_color.rgb = fill
    if border:
        box.line.color.rgb = border
        box.line.width = Pt(1.0)
    else:
        box.line.fill.background()

    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.18)
    tf.margin_right = Inches(0.16)
    tf.margin_top = Inches(0.12)
    tf.margin_bottom = Inches(0.10)
    tf.vertical_anchor = MSO_ANCHOR.TOP

    first = True
    if title:
        p = tf.paragraphs[0]
        first = False
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = title
        r.font.name = "Times New Roman"
        r.font.size = Pt(title_pt)
        r.font.bold = True
        r.font.color.rgb = title_color

    for b in (bullets or []):
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(4)
        p.line_spacing = 1.12
        if isinstance(b, tuple):
            lead, rest = b
            r1 = p.add_run()
            r1.text = lead
            r1.font.name = "Times New Roman"
            r1.font.size = Pt(font_pt)
            r1.font.bold = True
            r1.font.color.rgb = DARK_TXT
            r2 = p.add_run()
            r2.text = rest
            r2.font.name = "Times New Roman"
            r2.font.size = Pt(font_pt)
            r2.font.color.rgb = DARK_TXT
        else:
            r = p.add_run()
            r.text = b
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_pt)
            r.font.color.rgb = DARK_TXT
    return box


def style_table(tbl, col_widths, data, font_pt=11.0, hdr_bg=RGBColor(68, 114, 196)):
    for idx, w in enumerate(col_widths):
        tbl.columns[idx].width = Inches(w)
    for ri, row in enumerate(data):
        for ci, val in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = hdr_bg
            elif ri % 2 == 1:
                cell.fill.fore_color.rgb = ALT_ROW
            else:
                cell.fill.fore_color.rgb = RGBColor(250, 252, 255)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if (ri == 0 or ci > 0 and len(str(val)) < 18) else PP_ALIGN.LEFT
            r = p.add_run()
            r.text = str(val)
            r.font.name = "Times New Roman"
            r.font.size = Pt(font_pt if ri > 0 else font_pt + 0.5)
            r.font.bold = (ri == 0 or ci == 0)
            r.font.color.rgb = WHITE if ri == 0 else DARK_TXT


def add_img_box(sl, img_path, left, top, width=None, height=None, caption=None):
    kw = {}
    if width is not None:
        kw["width"] = Inches(width)
    if height is not None:
        kw["height"] = Inches(height)
    pic = sl.shapes.add_picture(img_path, Inches(left), Inches(top), **kw)
    if caption:
        cap_w = pic.width.inches
        cap_top = top + pic.height.inches + 0.04
        tb = sl.shapes.add_textbox(Inches(left), Inches(cap_top), Inches(cap_w), Inches(0.32))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = caption
        r.font.name = "Times New Roman"
        r.font.size = Pt(10.5)
        r.font.bold = True
        r.font.italic = True
        r.font.color.rgb = BLUE_HDR
    return pic


def prepare_live_demo_panel():
    # Create clean crisp 2-panel live showcase image: Input Leaf -> Live HF ZeroGPU Swin-Tiny + Grad-CAM Heatmap
    orig_p = os.path.join(RAPPER_DIR, "kaggle_outputs", "k2", "cache_raw_256", "01819.jpg")
    live_webp = r"C:\Users\anike\AppData\Local\Temp\gradio\a538293558f040c43b76790b7899bbd3622e34460f3ed23facec1dd306761b85\image.webp"
    out_panel = os.path.join(SCRATCH, "live_hf_panel.png")
    im1 = Image.open(orig_p).convert("RGB").resize((420, 420), Image.Resampling.BICUBIC)
    im2 = Image.open(live_webp).convert("RGB").resize((420, 420), Image.Resampling.BICUBIC)
    canvas = Image.new("RGB", (880, 455), (255, 255, 255))
    canvas.paste(im1, (10, 28))
    canvas.paste(im2, (450, 28))
    canvas.save(out_panel)
    return out_panel


def main():
    logo_small, logo_center = extract_template_logos()
    live_panel = prepare_live_demo_panel()

    prs = Presentation(TEMPLATE_PPTX)
    clear_all_slides(prs)
    TOTAL = 13

    # =========================================================
    # SLIDE 1: TITLE SLIDE (Presentation2.pptx exact visual grammar)
    # =========================================================
    s1 = add_blank_slide(prs)
    s1.shapes.add_picture(io.BytesIO(logo_small), Inches(0.0), Inches(0.0), width=Inches(0.86))

    tb1 = s1.shapes.add_textbox(Inches(1.15), Inches(0.45), Inches(11.1), Inches(1.45))
    tf1 = tb1.text_frame; tf1.word_wrap = True
    p = tf1.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = "Engineering Design and Innovation (EDI — ET3001) | Sem I (2026–27)"
    r.font.name = "Times New Roman"; r.font.size = Pt(18); r.font.bold = True; r.font.color.rgb = BLUE_HDR
    p2 = tf1.add_paragraph(); p2.alignment = PP_ALIGN.CENTER; p2.space_before = Pt(8)
    r2 = p2.add_run(); r2.text = "SmartAgri Advisor: Intelligent Crop Advisory & Leakage-Audited\nLeaf Disease Classification (Swin-Tiny & Grad-CAM)"
    r2.font.name = "Times New Roman"; r2.font.size = Pt(24); r2.font.bold = True; r2.font.color.rgb = NAVY

    tb_dept = s1.shapes.add_textbox(Inches(2.0), Inches(2.15), Inches(9.3), Inches(0.55))
    p_d = tb_dept.text_frame.paragraphs[0]; p_d.alignment = PP_ALIGN.CENTER
    r_d = p_d.add_run(); r_d.text = "Department of Computer Engineering  |  Group: TY CSF-17"
    r_d.font.name = "Times New Roman"; r_d.font.size = Pt(18); r_d.font.bold = True; r_d.font.color.rgb = DARK_TXT

    s1.shapes.add_picture(io.BytesIO(logo_center), Inches(5.92), Inches(2.90), width=Inches(1.48))

    bar_mid = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2.08), Inches(5.22), Inches(9.20), Inches(0.56))
    bar_mid.fill.solid(); bar_mid.fill.fore_color.rgb = VIT_BLUE; bar_mid.line.fill.background()
    pm = bar_mid.text_frame.paragraphs[0]; pm.alignment = PP_ALIGN.CENTER
    rm = pm.add_run(); rm.text = "BRACT'S, Vishwakarma Institute of Technology, Pune"
    rm.font.name = "Arial"; rm.font.size = Pt(20); rm.font.bold = True; rm.font.color.rgb = RGBColor(10, 20, 35)

    tb_sub = s1.shapes.add_textbox(Inches(2.1), Inches(5.85), Inches(9.15), Inches(0.75))
    tf_s = tb_sub.text_frame; tf_s.word_wrap = True
    ps1 = tf_s.paragraphs[0]; ps1.alignment = PP_ALIGN.CENTER
    rs1 = ps1.add_run(); rs1.text = "(An Autonomous Institute affiliated to Savitribai Phule Pune University)"
    rs1.font.name = "Arial"; rs1.font.size = Pt(14); rs1.font.bold = True
    ps2 = tf_s.add_paragraph(); ps2.alignment = PP_ALIGN.CENTER
    rs2 = ps2.add_run(); rs2.text = "(NBA and NAAC accredited, ISO 9001:2015 certified)"
    rs2.font.name = "Arial"; rs2.font.size = Pt(14); rs2.font.bold = True

    bar_f = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.0), Inches(7.14), Inches(13.333), Inches(0.36))
    bar_f.fill.solid(); bar_f.fill.fore_color.rgb = VIT_BLUE; bar_f.line.fill.background()
    pf = bar_f.text_frame.paragraphs[0]; pf.alignment = PP_ALIGN.CENTER
    rf = pf.add_run(); rf.text = "Department of Computer Engineering, VIT, Pune"
    rf.font.name = "Times New Roman"; rf.font.size = Pt(13); rf.font.bold = True; rf.font.color.rgb = RGBColor(10, 20, 35)

    # =========================================================
    # SLIDE 2: GROUP MEMBERS & GUIDE (Presentation2 Slide 2 format)
    # =========================================================
    s2 = add_blank_slide(prs)
    add_chrome(s2, logo_small, "Project Team Members & Mentorship (TY CSF-17)", 2, TOTAL)

    t_mem = s2.shapes.add_table(5, 5, Inches(0.75), Inches(1.25), Inches(11.83), Inches(3.85)).table
    mem_data = [
        ["Roll No.", "Class & Div", "G.R. / PRN No.", "Name of Student", "Email ID"],
        ["56", "TY CS-F", "12411456", "Aniket Santosh Khandare (Leader)", "aniket.khandare24@vit.edu"],
        ["68", "TY CS-F", "12413185", "Krishna Dinesh Khiraiya", "krishna.khiraiya24@vit.edu"],
        ["71", "TY CS-F", "12414536", "Sairaj Ramesh Khot", "sairaj.khot24@vit.edu"],
        ["72", "TY CS-F", "12411347", "Ritesh Vijay Khotale", "ritesh.khotale24@vit.edu"],
    ]
    style_table(t_mem, [1.0, 1.35, 1.75, 4.15, 3.58], mem_data, font_pt=13.5, hdr_bg=RGBColor(68, 114, 196))

    t_guide = s2.shapes.add_table(2, 2, Inches(0.75), Inches(5.45), Inches(11.83), Inches(1.30)).table
    guide_data = [
        ["Internal Project Guide", "Dr. Sangita Lade  |  Department of Computer Engineering, VIT Pune"],
        ["Industry Partner & Live ML App", "Vestige Agri (Organic Charts)  |  Live Demo: aniketkhandare-smartagri-ml-backend.hf.space"],
    ]
    style_table(t_guide, [3.3, 8.53], guide_data, font_pt=13.0, hdr_bg=RGBColor(237, 243, 249))
    for ci in (0, 1):
        c0 = t_guide.cell(0, ci)
        c0.fill.solid(); c0.fill.fore_color.rgb = ALT_ROW
        c0.text_frame.paragraphs[0].runs[0].font.color.rgb = NAVY
        c0.text_frame.paragraphs[0].runs[0].font.bold = (ci == 0)

    # =========================================================
    # SLIDE 3: INTRODUCTION & PROBLEM STATEMENT (from old PPT + final lens)
    # =========================================================
    s3 = add_blank_slide(prs)
    add_chrome(s3, logo_small, "Introduction & Problem Statement", 3, TOTAL)

    add_card(
        s3, 0.55, 1.10, 5.95, 5.70,
        title="1. Real-World Agronomic Bottleneck (Vestige Agri)",
        bullets=[
            ("• Crop Losses: ", "20%–40% annual smallholder yield loss across Groundnut, Chilli, and Soybean due to late foliar diagnosis."),
            ("• Static PDF Charts: ", "Vestige Agri distributes one-size-fits-all printed schedules that ignore farmer sowing dates, live rainfall, and NPK/pH profiles."),
            ("• Wash-off & Fungus Risk: ", "Spraying prior to heavy rain wastes input investment; high humidity accelerates fungal spread if lesions go undiagnosed."),
            ("• Survey Bottleneck: ", "Manual field officer visits cover only a small fraction of dispersed rural farms."),
        ],
        font_pt=13.0, title_pt=15.5,
    )
    add_card(
        s3, 6.80, 1.10, 5.95, 5.70,
        title="2. Scientific & ML Integrity Challenge",
        bullets=[
            ("• Core Technical Gap: ", "Existing pipelines isolate vision classifiers from weather/soil decision engines and run heavy models unsuitable for edge CPUs."),
            ("• Hidden Dataset Traps: ", "Public crop benchmarks suffer severe flaws—Soybean black-felt calibration card shortcuts (1.00 F1) and pre-split augmentation leakage."),
            ("• Overconfident Clinical Errors: ", "Early Leaf Spot chlorosis looks nearly identical to sunlit Healthy leaves without calibrated confidence and visual Grad-CAM proofs."),
            ("• Our Solution: ", "End-to-end 4-tier platform + 51-run leakage-audited ML pipeline deployed live with Swin-Tiny & Grad-CAM."),
        ],
        fill=RGBColor(240, 248, 244), border=RGBColor(180, 215, 192), title_color=ACCENT_GREEN,
        font_pt=13.0, title_pt=15.5,
    )

    # =========================================================
    # SLIDE 4: OBJECTIVES & 20-PAPER LITERATURE SURVEY (from old PPT + Mendeley audit)
    # =========================================================
    s4 = add_blank_slide(prs)
    add_chrome(s4, logo_small, "Project Objectives & Literature Review (20 Papers)", 4, TOTAL)

    add_card(
        s4, 0.55, 1.05, 12.20, 2.05,
        title="Four Primary Engineering Objectives (100% Realized)",
        bullets=[
            ("1. Dynamic Stage Advisory: ", "Digitize Vestige Agri organic schedules into a personalized sowing-to-harvest rule engine."),
            ("2. Audited Vision Models: ", "Eliminate shortcut/split leakage and benchmark 5 pretrained backbones (Swin-Tiny 92.38%, EffNet-B0 9.02 ms) + Grad-CAM."),
            ("3. Weather & Soil Fusion: ", "Gate sprays on OpenWeatherMap forecasts (pop > 0.60 -> delay 2 days) & scale organic dosage using NPK/pH."),
            ("4. Multi-Tier Platform: ", "Deliver Django REST API, React Admin Console, Flutter Offline Mobile App, and live ZeroGPU Grad-CAM Space."),
        ],
        font_pt=11.8, title_pt=14.0,
    )

    t_lit = s4.shapes.add_table(6, 4, Inches(0.55), Inches(3.30), Inches(12.20), Inches(3.55)).table
    lit_rows = [
        ["Study / Author & Venue", "Target & Models", "Reported Score", "Identified Gap Addressed by Our Work"],
        ["Krishna et al. (2025), MDPI J", "Multi-dataset (EffNet-B3, ResNet50)", "80.2% -> 73.3% (PlantDoc)", "Cross-domain drop; requires strict leakage & domain auditing."],
        ["Aishwarya & Reddy (2023), Data in Brief", "Karnataka Groundnut (3,058 Raw / 10k)", "Baseline Dataset Release", "Pre-split dr_ 10k folder creates 44.5% test-train cos >= 0.90 overlap."],
        ["Suresh & Seetharaman (2023), MTA", "Groundnut (Swin / ResNet / GLD-HML)", "96.50% reported", "Heavy transformers unprofiled for ONNX CPU latency or ECE calibration."],
        ["Qureshi (2024), MDPI Computers", "Groundnut (GNut: ResNet50+DenseNet)", "92.5% few-shot", "Lacks burst-shot group deduplication & Grad-CAM ELS boundary analysis."],
        ["Ganorkar et al. (2025) / Afzal (2025)", "Crop Recommendation (NPK / Climate)", "91%–99% (RF / RNN)", "Disconnected from leaf pathology; our fusion unifies both in one API."],
    ]
    style_table(t_lit, [3.35, 2.85, 2.15, 3.85], lit_rows, font_pt=10.5)

    # =========================================================
    # SLIDE 5: SYSTEM ARCHITECTURE & FULL-STACK ECOSYSTEM (Teammates' App/Web + ML)
    # =========================================================
    s5 = add_blank_slide(prs)
    add_chrome(s5, logo_small, "Decoupled 4-Tier System Architecture (Full Stack)", 5, TOTAL)

    arch_img = os.path.join(BASE_DIR, "smartagri_system_architecture.png")
    add_img_box(s5, arch_img, 0.45, 1.15, width=6.65, caption="End-to-End Platform Architecture (Django, React, Flutter & ML Microservice)")

    add_card(
        s5, 7.30, 1.10, 5.55, 5.75,
        title="Integrated Modules (Built Across Team)",
        bullets=[
            ("• Web Admin Console (React + Vite): ", "Crop/stage catalog CRUD, survey officer verification queues, product dosing thresholds & analytics."),
            ("• Field Mobile Client (Flutter): ", "Camera framing, offline SQLite survey queue for rural zones without signal, & EXIF metadata stripping."),
            ("• Central Gateway (Django REST): ", "8 modular apps, 11 PostgreSQL/SQLite tables, custom JWT RBAC (Admin / Officer / Farmer). Only DB accessor."),
            ("• ML + Weather/Soil Fusion (FastAPI): ", "Stateless X-API-Key microservice calling OpenWeatherMap 48h forecasts & NPK/pH dosage multipliers."),
            ("• Standalone Research Space (HF ZeroGPU): ", "Pure Groundnut Swin-Tiny + Grad-CAM UI deployed live for verifiable presentation demo."),
        ],
        font_pt=11.8, title_pt=14.5,
    )

    # =========================================================
    # SLIDE 6: TECHNOLOGY STACK & MULTI-CROP DATASETS (from old PPT)
    # =========================================================
    s6 = add_blank_slide(prs)
    add_chrome(s6, logo_small, "Technology Stack & Dataset Coverage", 6, TOTAL)

    stack_img = os.path.join(OLD_IMGS, "s09_i02_769x429.jpg")
    add_img_box(s6, stack_img, 0.45, 1.15, width=6.45, caption="SmartAgri Tech Stack: React, Flutter, Django DRF, PyTorch/ONNX, HF Spaces")

    t_ds = s6.shapes.add_table(5, 4, Inches(7.10), Inches(1.15), Inches(5.75), Inches(3.25)).table
    ds_rows = [
        ["Crop Dataset", "Images / Classes", "Cleaning & Audit", "Baseline / Upgrade"],
        ["Chilli (Mendeley)", "8,814 / 6 cls", "70/15/15 verified split", "MobileNetV2: 98.1%"],
        ["Soybean (Kaggle)", "1,109 / 8 cleaned", "Purged 2 calibration-card classes", "MobileNetV2: 79.3%"],
        ["Groundnut Raw_Data", "3,058 / 5 cls", "2,941 leaf clusters (cos>=0.955)", "Swin-Tiny: 92.38%"],
        ["Groundnut 10k Arch.", "10,360 / 6 cls", "Exposed 98.8% test dr_ leakage", "Drop: -17.06 pp"],
    ]
    style_table(t_ds, [1.55, 1.30, 1.65, 1.25], ds_rows, font_pt=10.0)

    add_card(
        s6, 7.10, 4.65, 5.75, 2.20,
        title="Platform Engineering Highlights",
        bullets=[
            ("• On-Edge Speed: ", "MobileNetV2 (8.74 MiB ONNX) runs in 32.06–32.22 ms E2E on CPU; EfficientNet-B0 runs 9.02 ms forward."),
            ("• Zero Cost Stack: ", "100% open-source Python, PyTorch, timm, ONNX Runtime, Django, React, Flutter & Kaggle T4 / HF ZeroGPU."),
        ],
        font_pt=11.5, title_pt=13.5,
    )

    # =========================================================
    # SLIDE 7: DATA HYGIENE 1 — SHORTCUT & PRE-SPLIT LEAKAGE PROOF
    # =========================================================
    s7 = add_blank_slide(prs)
    add_chrome(s7, logo_small, "Forensic Data Audit: Exposing Shortcuts & 10k Leakage", 7, TOTAL)

    k3_img = os.path.join(RAPPER_DIR, "kaggle_outputs", "k3", "k3_nn_leakage_pairs.png")
    add_img_box(s7, k3_img, 0.45, 1.15, width=7.25, caption="10k Official Test (top) vs. Nearest Train Sibling (bottom): Rotated/Zoomed Exact Copies (cos >= 0.97)")

    t_leak = s7.shapes.add_table(5, 4, Inches(7.90), Inches(1.15), Inches(4.95), Inches(2.55)).table
    lk_rows = [
        ["Model", "Official Leaky", "Clean Group", "Collapse"],
        ["MobileNetV2", "96.55 ± 0.12%", "79.49 ± 5.74%", "-17.06 pp"],
        ["ResNet50", "98.06 ± 0.38%", "89.38 ± 3.32%", "-8.68 pp"],
        ["Soybean Cards", "1.00 / 0.90 F1", "Purged", "Shortcut Fixed"],
        ["10k Cosine Match", "44.5% >= 0.90", "70.7% >= 0.85", "87.4/98.8% dr_"],
    ]
    style_table(t_leak, [1.30, 1.25, 1.30, 1.10], lk_rows, font_pt=10.0)

    add_card(
        s7, 7.90, 3.90, 4.95, 2.95,
        title="Why Pre-Augmented 10k Archives Mislead",
        bullets=[
            ("• Cause of Leakage: ", "6,915 train (87.4%) and 2,421 test files (98.8%) carry dr_ Keras augmentation prefixes applied BEFORE splitting."),
            ("• Zero Hash Matches: ", "Random shifts/rotations fool MD5 & exact hashes, yet ResNet50 embeddings catch identical physical leaves across splits."),
            ("• Valid Fix: ", "We exclude the leaky 10k archive, split clean physical leaf groups first, and augment ONLY on the fly inside training."),
        ],
        font_pt=11.0, title_pt=13.5,
    )

    # =========================================================
    # SLIDE 8: DATA HYGIENE 2 — RAW_DATA DEDUPLICATION (3,058 -> 2,941)
    # =========================================================
    s8 = add_blank_slide(prs)
    add_chrome(s8, logo_small, "Deduplication Pipeline on Raw_Data (N = 3,058)", 8, TOTAL)

    dup_img = os.path.join(RAPPER_DIR, "kaggle_outputs", "k2", "k2_dup_clusters.png")
    add_img_box(s8, dup_img, 0.45, 1.15, width=6.60, caption="Burst-Shot Leaf Clusters Grouped by 64-bit dhash <= 4 or ResNet50 cos >= 0.955")

    t_sp = s8.shapes.add_table(7, 5, Inches(7.25), Inches(1.15), Inches(5.60), Inches(3.20)).table
    sp_rows = [
        ["Groundnut Class", "Total", "Train", "Val", "Test"],
        ["Healthy Leaf", "929", "667", "134", "128"],
        ["Early Leaf Spot", "885", "609", "136", "140"],
        ["Late Leaf Spot", "689", "495", "96", "98"],
        ["Nutrition Defic.", "329", "235", "46", "48"],
        ["Rust", "226", "168", "30", "28"],
        ["Total (2,941 Groups)", "3,058", "2,174", "442", "442"],
    ]
    style_table(t_sp, [1.80, 0.95, 0.95, 0.95, 0.95], sp_rows, font_pt=10.5)

    add_card(
        s8, 7.25, 4.55, 5.60, 2.30,
        title="Strict Integrity Guarantees",
        bullets=[
            ("• All 3,058 Kept, Zero Leak: ", "177 near-duplicate burst shots (5.79%) were grouped into shared cluster IDs via StratifiedGroupKFold, preventing 106 cross-split leaks."),
            ("• Quality Passed: ", "100% uniform 1200x800 images, 0 corrupt, 0 MD5 collisions, 0 EXIF rotations, blur > 15."),
        ],
        font_pt=11.3, title_pt=13.5,
    )

    # =========================================================
    # SLIDE 9: 5-ARCHITECTURE BENCHMARK & PARETO FRONTIER (39 K2 RUNS)
    # =========================================================
    s9 = add_blank_slide(prs)
    add_chrome(s9, logo_small, "5-Model Benchmark (3 Seeds) & Accuracy–Latency Tradeoff", 9, TOTAL)

    pareto_img = os.path.join(BASE_DIR, "ieee_final_figs", "fig_leakage_pareto_1col.png")
    add_img_box(s9, pareto_img, 1.15, 1.02, height=5.32, caption="(a) 10k Leakage Drop & (b) Clean Raw_Data ONNX Latency Pareto Frontier")

    t_b = s9.shapes.add_table(7, 6, Inches(6.25), Inches(1.15), Inches(6.60), Inches(3.25)).table
    b_rows = [
        ["Model (Loss)", "Params", "Acc (%)", "F1 (%)", "ECE->T", "ONNX ms"],
        ["Swin-Tiny (CE)", "27.5M", "92.38±.52", "94.14", ".047->.031", "116.4"],
        ["ConvNeXt-T (Focal)", "27.8M", "91.86±.78", "93.76", ".027->.028", "55.6"],
        ["ConvNeXt-T (CE)", "27.8M", "90.35±.57", "92.00", ".077->.030", "55.6"],
        ["EfficientNet-B0", "4.01M", "87.71±.79", "89.80", ".085->.040", "9.02"],
        ["MobileNetV2 (CE)", "2.23M", "85.97±1.36", "87.75", ".069->.044", "8.91"],
        ["ResNet50 (CE)", "23.5M", "84.92±1.07", "86.00", ".054->.030", "38.27"],
    ]
    style_table(t_b, [1.55, 0.82, 1.15, 0.88, 1.15, 1.05], b_rows, font_pt=10.0)

    add_card(
        s9, 6.25, 4.60, 6.60, 2.25,
        title="Key Architectural & Ablation Findings",
        bullets=[
            ("• Winner (Accuracy): ", "Swin-Tiny reaches 92.38% mean accuracy (92.99% seed-0, 0.991 ROC-AUC) via hierarchical shifted windows."),
            ("• Winner (Edge CPU): ", "EfficientNet-B0 beats MobileNetV2 (+1.74 pp) & ResNet50 (+2.79 pp) at 9.02 ms CPU latency (15.29 MB)."),
            ("• Pretraining & Calibration: ", "ImageNet adds +13.04 pp (MobileNetV2) / +8.68 pp (ResNet50); Focal loss yields best raw ECE (0.027)."),
        ],
        font_pt=11.0, title_pt=13.5,
    )

    # =========================================================
    # SLIDE 10: CONFUSION MATRICES & GRAD-CAM INTERPRETABILITY
    # =========================================================
    s10 = add_blank_slide(prs)
    add_chrome(s10, logo_small, "Confusion Matrix & Grad-CAM Diagnostic Findings", 10, TOTAL)

    cm_img = os.path.join(RAPPER_DIR, "kaggle_outputs", "k2", "k2_cm_5models.png")
    cam_img = os.path.join(RAPPER_DIR, "kaggle_outputs", "k2", "k2_gradcam.png")
    add_img_box(s10, cm_img, 0.92, 0.96, height=2.36, caption="Seed-0 Held-Out Test Confusion Matrices Across All 5 Pretrained Families (N = 442)")
    add_img_box(s10, cam_img, 0.48, 3.76, height=2.84, caption="ConvNeXt-Tiny Grad-CAM: Necrotic Pustules vs. Early Chlorosis")

    add_card(
        s10, 6.40, 3.76, 6.45, 3.14,
        title="What Causes Remaining Errors?",
        bullets=[
            ("• Clean Macro-Classes: ", "Late Leaf Spot (99.5% F1), Nutrition Deficiency (98.0% F1), and minority Rust (97.6% F1) separate near-cleanly."),
            ("• Clinical Boundary: ", "Nearly every error lies between Early Leaf Spot (ELS) & Healthy Leaf due to subtle early chlorosis & sunlit glare."),
            ("• Transformer Improvement: ", "Swin-Tiny & ConvNeXt cut ELS miss-rate vs. ResNet50 by more than half (ELS F1: 77.9% -> 88.2%)."),
        ],
        font_pt=11.5, title_pt=13.5,
    )

    # =========================================================
    # SLIDE 11: LIVE HUGGING FACE DEPLOYMENT (PURE GROUNDNUT SWIN + HEATMAP)
    # =========================================================
    s11 = add_blank_slide(prs)
    add_chrome(s11, logo_small, "Live Groundnut Showcase: Swin-Tiny + Grad-CAM on Hugging Face", 11, TOTAL)

    add_img_box(s11, live_panel, 0.45, 1.25, width=7.10, caption="Left: Uploaded Leaf (01819.jpg)  |  Right: Live ZeroGPU Stage-3 14x14 Grad-CAM Heatmap (95.5% Late Leaf Spot)")

    add_card(
        s11, 7.75, 1.15, 5.10, 5.70,
        title="Deployed Live ZeroGPU App Details",
        bullets=[
            ("• Live Endpoint: ", "https://aniketkhandare-smartagri-ml-backend.hf.space (Hardware: zero-a10g, Status: RUNNING)."),
            ("• Streamlined Scope: ", "Stripped legacy multi-crop/weather/dosage forms for a pure Image -> Prediction + Heatmap showcase."),
            ("• Best Model Deployed: ", "Swin-Tiny seed-0 (55.1 MB FP16 stored, upcast FP32, T=1.91 calibrated probabilities across 5 classes)."),
            ("• Sharp Stage-3 14x14 Grad-CAM: ", "Hooks layers[-2].blocks[-1].norm1 instead of 7x7 final norm, pinpointing exact fungal lesions on leaflets cleanly."),
            ("• Live Verified Result: ", "Late Leaf Spot 95.5%, Rust 3.0%, Early Leaf Spot 1.2%."),
        ],
        fill=RGBColor(240, 248, 244), border=RGBColor(180, 215, 192), title_color=ACCENT_GREEN,
        font_pt=11.5, title_pt=14.0,
    )

    # =========================================================
    # SLIDE 12: QUALITY ENGINEERING, COST & 10 CLAIMED SDGs
    # =========================================================
    s12 = add_blank_slide(prs)
    add_chrome(s12, logo_small, "Quality Engineering, Security/Safety, Cost & SDG Mapping", 12, TOTAL)

    add_card(
        s12, 0.45, 1.10, 5.90, 2.75,
        title="Security, Safety & Environmental Checks",
        bullets=[
            ("• Security (7/7 Passed): ", "JWT role auth, X-API-Key, weights_only=True model load, PIL validation, EXIF strip, SQLi/XSS ORM sanitization."),
            ("• Safety (6/6 Passed): ", "T=1.91 calibration (ECE 0.0382), Stage-3 Grad-CAM visual audit, rain gating (pop > 0.60), human review."),
            ("• Green Footprint: ", "~0.065 kWh T4 training; 9.02 ms ONNX CPU execution; Actual cost INR 500 vs. INR 1,04,000 est."),
        ],
        font_pt=11.0, title_pt=13.5,
    )

    add_card(
        s12, 0.45, 4.00, 5.90, 2.90,
        title="NBA CO–PO–PSO Attainment Summary",
        bullets=[
            ("• CO1–CO3 (Problem, SRS, Team): ", "Mapped to Vestige Agri digitization & 4-member agile module ownership (PO2, PO3, PO9, PO11)."),
            ("• CO4–CO5 (Design & Engineering): ", "4-tier FastAPI/Django/React/Flutter & 5-arch Swin/ConvNeXt/EffNet benchmarks (PO1, PO3, PO5, PSO1–3)."),
            ("• CO6 (Rigorous Validation): ", "51 Kaggle runs, 10k leakage proof & SEC/SAF testing (PO4, PO10, PO12, PSO4)."),
        ],
        font_pt=11.0, title_pt=13.5,
    )

    t_sdg = s12.shapes.add_table(11, 4, Inches(6.55), Inches(1.10), Inches(6.30), Inches(5.80)).table
    sdg_rows = [
        ["Claimed UN SDG (10 of 17 Evidenced)", "Primary Focus", "Quality Role", "Avg"],
        ["SDG 2 — Zero Hunger (Core)", "20–40% loss cut", "Bio-yield safeguard", "5.00"],
        ["SDG 12 — Responsible Consumption (Core)", "Micro-dosing", "Eliminate spray waste", "4.83"],
        ["SDG 15 — Life on Land (Core)", "Soil ecology", "Organic inputs", "4.67"],
        ["SDG 3 — Good Health & Well-being", "Low toxicity", "Safe rural produce", "4.67"],
        ["SDG 8 — Decent Work & Econ. Growth", "Field speed", "Officer efficiency", "4.67"],
        ["SDG 9 — Industry, Innovation & Infra.", "Swin + EffNet", "9ms Edge + Space", "4.67"],
        ["SDG 1 — No Poverty", "Input savings", "Income protection", "4.50"],
        ["SDG 13 — Climate Action", "Rain gating", "No wash-off loss", "4.33"],
        ["SDG 17 — Partnerships for the Goals", "VIT + Vestige", "Open research", "4.33"],
        ["SDG 6 — Clean Water & Sanitation", "Aquifer safety", "Runoff reduction", "4.17"],
    ]
    style_table(t_sdg, [2.75, 1.35, 1.45, 0.75], sdg_rows, font_pt=10.0)

    # =========================================================
    # SLIDE 13: CONCLUSION & COMPLETE DELIVERABLES (100% READY)
    # =========================================================
    s13 = add_blank_slide(prs)
    add_chrome(s13, logo_small, "Conclusion & Verified Final Deliverables", 13, TOTAL)

    add_card(
        s13, 0.45, 1.15, 5.95, 5.65,
        title="Key Project Contributions (100% Complete)",
        bullets=[
            ("1. Complete Platform Ecosystem: ", "React Admin Portal, Flutter Offline Field App, Django REST Gateway & Vestige Weather/Soil Engine."),
            ("2. Forensic Leakage Discovery: ", "Proved 87.4%/98.8% dr_ 10k leakage drops MobileNetV2 by -17.06 pp & ResNet50 by -8.68 pp."),
            ("3. Deduplicated Benchmark: ", "Grouped 3,058 Raw_Data into 2,941 clean leaf clusters; benchmarked 5 models across 3 seeds (51 runs)."),
            ("4. Top Accuracy & Calibration: ", "Swin-Tiny 92.38% | ConvNeXt+Focal 91.86% (0.027 ECE) | EfficientNet-B0 87.71% (9.02 ms CPU)."),
            ("5. Live Verifiable Showcase: ", "Pure Groundnut Swin-Tiny + Stage-3 14x14 Grad-CAM live on Hugging Face ZeroGPU."),
        ],
        fill=RGBColor(240, 248, 244), border=RGBColor(180, 215, 192), title_color=ACCENT_GREEN,
        font_pt=12.0, title_pt=15.0,
    )

    t_del = s13.shapes.add_table(8, 3, Inches(6.60), Inches(1.15), Inches(6.28), Inches(5.65)).table
    del_rows = [
        ["Submission Item", "Status", "Deliverable Artifact"],
        ["1. EDI Report (16 Ch.)", "Ready\nPDF/DOCX", "TY_F_17_EDI_Project_Report.pdf (A4, 14/12/11pt)"],
        ["2. Final Presentation", "Ready\nPPTX/PDF", "SmartAgri_Advisor_Final_Presentation.pptx (13 slides)"],
        ["3. Literature Review", "Ready\nXLSX/PDF", "SmartAgri_Literature_Survey_20Papers (20 papers)"],
        ["4. FF 180 Form", "Ready\nPDF/DOCX", "FF180_SmartAgri_Advisor.pdf (Rev 1 & 2)"],
        ["5. IEEE Research Paper", "Ready\nPDF/TeX", "Groundnut_IEEE_Research_Paper.pdf (5 pages)"],
        ["6. Student Log Book", "Ready\nPDF/DOCX", "Student_LogBook_TY_CSF_17.pdf (22 pages)"],
        ["7. SDG / CO-PO-PSO", "Ready\nXLSX/PDF", "TY_CSF_17_SDG_CO_PO_PSO_Mapping"],
    ]
    style_table(t_del, [1.62, 1.14, 3.52], del_rows, font_pt=10.2)

    prs.save(OUT_PPTX)
    shutil.copy2(OUT_PPTX, os.path.join(RAPPER_DIR, os.path.basename(OUT_PPTX)))
    print("Saved PPTX:", OUT_PPTX)

    # Export PPTX -> PDF via PowerPoint COM for visual verification
    pythoncom.CoInitialize()
    try:
        ppt = win32com.client.Dispatch("PowerPoint.Application")
        deck = ppt.Presentations.Open(os.path.abspath(OUT_PPTX), WithWindow=False)
        deck.SaveAs(os.path.abspath(OUT_PDF), 32)
        deck.Close()
        ppt.Quit()
        shutil.copy2(OUT_PDF, os.path.join(RAPPER_DIR, os.path.basename(OUT_PDF)))
        print("Exported PPT PDF:", OUT_PDF)
    finally:
        pythoncom.CoUninitialize()


if __name__ == "__main__":
    main()
