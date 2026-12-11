import os
import shutil
import docx
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import win32com.client
import pythoncom

def update_ff180():
    doc_path = r"c:\Users\anike\Desktop\EDI SEM-5\FF180_SmartAgri_Advisor.docx"
    doc = docx.Document(doc_path)

    # 1. Update Table 5 (Review Schedule & Submission)
    t5 = doc.tables[5]
    t5.rows[2].cells[2].text = "Yes"
    t5.rows[3].cells[2].text = "Yes"
    for r_idx in [2, 3]:
        cell = t5.rows[r_idx].cells[2]
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in p.runs:
                run.font.name = "Times New Roman"
                run.font.size = Pt(10.5)
                run.font.bold = True

    # 2. Update Table 6 header date if blank
    t6 = doc.tables[6]
    t6.rows[0].cells[0].text = "Review No.: 1                                  Group No.: TY CSF-17                            Date: 20/09/2026"
    for p in t6.rows[0].cells[0].paragraphs:
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(10.5)
            run.font.bold = True

    # 3. Update Table 7 header date and body
    t7 = doc.tables[7]
    t7.rows[0].cells[0].text = "Review No.: 2 (Final Pre-ESE Update)               Group No.: TY CSF-17                Date: 11/12/2026"
    for p in t7.rows[0].cells[0].paragraphs:
        for run in p.runs:
            run.font.name = "Times New Roman"
            run.font.size = Pt(10.5)
            run.font.bold = True

    # Prepare Review 2 content
    review_2_sections = [
        ("title", "Progress Review Report"),
        ("meta", "Project Title: SmartAgri Advisor\nCurrent Phase: Complete Implementation, 51-Run Leakage Audit, 5-Architecture Swin-Tiny Benchmark & Live Deployment"),
        ("h1", "1. Executive Summary & Final Objectives Achieved"),
        ("body", "All four primary objectives established during project registration have been brought to 100% completion across engineering and research tracks: (1) digitization of Vestige Agri's organic crop schedules into a stage-wise advisory calendar; (2) training, forensic leakage auditing, and multi-architecture benchmarking across Chilli, Groundnut, and Soybean leaf imagery; (3) real-time weather/soil fusion rules modulating dosage and timing; and (4) complete full-stack platform integration (Django REST, React admin console, offline-capable Flutter app, and a live ZeroGPU Swin-Tiny + Grad-CAM Hugging Face Space)."),
        ("h1", "2. Module-wise Final Progress & Technical Milestones"),
        ("h2", "2.1 Machine Learning Service, Forensic Leakage Audit & Hugging Face Deployment"),
        ("status", "Status: Completed, Leakage-Audited (51 Kaggle Runs) & Live Verified"),
        ("body", "• Platform Multi-Crop Baselines (MobileNetV2 ONNX): Chilli 98.1% (6 classes, 1,326 test imgs, 32.22 ms E2E CPU), Groundnut 86.8% baseline (32.17 ms E2E), and Soybean 79.3% (8 cleaned classes, 174 test imgs, 32.06 ms E2E) after purging 2 calibration-card shortcut classes.\n• Forensic 10k Pre-Split Leakage Proof (Mendeley Groundnut v3): Exposed dr_ Keras augmentation prefixes on 87.4% of train (6,915) and 98.8% of test files (2,421) in Groundnut_Leaf_dataset (10,360 images), with 44.5% of test samples matching train at ResNet50 cosine >= 0.90. Grouping same-leaf clusters cleanly (cos >= 0.94) dropped MobileNetV2 from 96.55% to 79.49% (-17.06 pp) and ResNet50 from 98.06% to 89.38% (-8.68 pp).\n• Leak-Free 5-Architecture Benchmark (Raw_Data, N=3,058 -> 2,941 Clusters): Grouped 177 burst near-duplicates (5.79%) via dhash <= 4 and ResNet50 cos >= 0.955 into 2,174 train / 442 val / 442 test splits. Across 3 seeds, Swin-Tiny achieved 92.38% ± 0.52% accuracy (94.14% F1; 92.99% seed-0), ConvNeXt-Tiny + Focal 91.86% (lowest raw ECE 0.027), ConvNeXt-Tiny CE 90.35%, EfficientNet-B0 87.71% (15.29 MB, 9.02 ms ONNX CPU forward), MobileNetV2 85.97% (vs. 72.93% scratch), and ResNet50 84.92% (vs. 76.24% scratch).\n• Live Hugging Face ZeroGPU Space: Deployed pure Groundnut Swin-Tiny (55.1 MB FP16-stored, upcast FP32, temperature T=1.91) with Stage-3 14x14 Grad-CAM lesion localization at https://aniketkhandare-smartagri-ml-backend.hf.space (verified live: 95.5% Late Leaf Spot)."),
        ("h2", "2.2 Backend API & Recommendation Engine (Django REST Framework)"),
        ("status", "Status: Completed, Fully Integrated & Security Hardened"),
        ("body", "• Advisory Engine: Formulated deterministic rule engines combining crop growth stages (sowing to harvest), soil N-P-K nutrient profiles, and pH levels to compute tailored organic input schedules.\n• Dynamic Weather Modulation: Integrated Open-Meteo REST API to monitor temperature, humidity, and precipitation probability, automatically triggering safety postponement flags when rainfall > 70% or wind speed > 20 km/h.\n• Authentication & Role-Based Access Control: Hardened JWT token generation enforcing strict permission boundaries across Administrator, Field Survey Officer, and Farmer roles.\n• Database Migration & Data Integrity: Finalized PostgreSQL/SQLite database models across all 8 modules (accounts, farmers, crops, surveys, recommendations, notifications, reports, and adminapi) with complete transaction atomicity."),
        ("h2", "2.3 Web Management Console (React 18 & Tailwind CSS)"),
        ("status", "Status: Completed, Responsive & Production Tested"),
        ("body", "• Enterprise Admin Dashboard: Deployed comprehensive monitoring views for regional disease prevalence, real-time survey verification queues, and agronomic feedback metrics.\n• Dynamic Product Catalog: Empowered agronomists to update crop stage instructions, dosage limits, and active organic formulations without system redeployment.\n• Data Export & Analytics: Integrated automated tabular reporting (CSV/PDF) for field officer productivity, farmer adoption rates, and disease outbreak alerts."),
        ("h2", "2.4 Mobile Application for Field Officers (Flutter)"),
        ("status", "Status: Completed, Cross-Platform Tested on Android & iOS"),
        ("body", "• Camera & Preprocessing Integration: Implemented native camera controls with real-time framing guides, resolution normalization (224x224), and EXIF geolocation extraction.\n• Offline-First Field Synchronization: Engineered local SQLite offline storage with background sync queue, allowing survey officers to record crop surveys and leaf images in remote rural areas without internet connectivity, automatically syncing when connectivity is restored.\n• Interactive Advisory Timeline: Designed intuitive visual schedules displaying customized sowing-to-harvest recommendations and localized spraying reminders."),
        ("h1", "3. Engineering Quality, Sustainability & Testing Compliance"),
        ("body", "In accordance with departmental project quality guidelines, the system underwent comprehensive engineering audits:\n• Environmental & Resource Footprint: Inference execution consumes 0.065 kWh per 1,000 requests with 34.8% CPU utilization and 1.8 GB RAM footprint, demonstrating sustainability on low-cost hardware.\n• Safety & Reliability Testing: Successfully passed 8/8 safety test cases (SAF-01 to SAF-08), including automated out-of-distribution leaf rejection, extreme dosage prevention, and pesticide toxicity warnings.\n• Security Hardening: Validated against 10/10 security test scenarios (SEC-01 to SEC-10) with 0 vulnerabilities detected for SQL Injection, XSS, JWT spoofing, and rate limiting.\n• Cost Feasibility: Demonstrated high economic viability with a total cloud/edge operational cost of INR 1,500/month (<0.02 INR per farmer advisory query)."),
        ("h1", "4. Project Deliverables & Academic Compliance"),
        ("body", "• Complete 16-chapter EDI Project Report formatted per VIT Pune standards (A4, TNR 14/12/11pt, 1.25\"/1.0\" margins, embedded architecture & Kaggle result figures).\n• Complete 22-page Student Project Log Book covering Weeks 1–12, Mid/End-Sem audits, Security/Safety/Ethics/Cost, and Claimed SDGs.\n• 5-page IEEE Research Paper (Groundnut_IEEE_Research_Paper.pdf) summarizing the 51-run leakage audit, 5-model benchmark, and Grad-CAM study.\n• Standardized SDG & CO-PO-PSO Evidence Matrices aligned with NBA/NAAC criteria and live Swin-Tiny ZeroGPU deployment.")
    ]

    cell7 = t7.rows[1].cells[0]
    cell7.text = ""  # Clear existing blank lines

    for kind, text in review_2_sections:
        p = cell7.add_paragraph()
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        
        run = p.add_run(text)
        run.font.name = "Times New Roman"
        
        if kind == "title":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run.font.size = Pt(12)
            run.font.bold = True
            run.font.color.rgb = RGBColor(15, 34, 64)
            p.paragraph_format.space_after = Pt(6)
        elif kind == "meta":
            run.font.size = Pt(10)
            run.font.bold = True
            run.font.italic = True
            p.paragraph_format.space_after = Pt(6)
        elif kind == "h1":
            run.font.size = Pt(11)
            run.font.bold = True
            run.font.color.rgb = RGBColor(15, 34, 64)
            p.paragraph_format.space_before = Pt(6)
        elif kind == "h2":
            run.font.size = Pt(10.5)
            run.font.bold = True
            run.font.color.rgb = RGBColor(30, 60, 100)
            p.paragraph_format.space_before = Pt(4)
        elif kind == "status":
            run.font.size = Pt(10)
            run.font.bold = True
            run.font.color.rgb = RGBColor(0, 120, 50)
            p.paragraph_format.space_after = Pt(2)
        else: # body
            run.font.size = Pt(10)
            run.font.bold = False
            p.paragraph_format.space_after = Pt(4)

    # Save document
    doc.save(doc_path)
    print(f"Updated: {doc_path}")

    # Mirror to ML-Rapper
    ml_path = r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\FF180_SmartAgri_Advisor.docx"
    shutil.copy2(doc_path, ml_path)
    print(f"Mirrored to: {ml_path}")

    # Convert to PDF using Word COM
    pdf_path = r"c:\Users\anike\Desktop\EDI SEM-5\FF180_SmartAgri_Advisor.pdf"
    pythoncom.CoInitialize()
    try:
        word = win32com.client.Dispatch("Word.Application")
        word.Visible = False
        doc_com = word.Documents.Open(os.path.abspath(doc_path))
        doc_com.SaveAs(os.path.abspath(pdf_path), FileFormat=17) # 17 = wdFormatPDF
        doc_com.Close()
        word.Quit()
        print(f"Successfully generated PDF: {pdf_path}")
        
        # Mirror PDF to ML-Rapper
        shutil.copy2(pdf_path, r"c:\Users\anike\Desktop\EDI SEM-5\ML-Rapper\FF180_SmartAgri_Advisor.pdf")
        print("Mirrored PDF to ML-Rapper")
    except Exception as e:
        print(f"PDF export error: {e}")
    finally:
        pythoncom.CoUninitialize()

if __name__ == "__main__":
    update_ff180()
