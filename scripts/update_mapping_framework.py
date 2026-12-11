import os, sys, shutil
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = r"C:\Users\anike\Desktop\EDI SEM-5"
LOGO_PATH = os.path.join(BASE_DIR, "vit_logo_2.png")
XLSX_PATH = os.path.join(BASE_DIR, "TY_CSF_17_SDG_CO_PO_PSO_Mapping.xlsx")
DOCX_PATH = os.path.join(BASE_DIR, "TY_CSF_17_SDG_CO_PO_PSO_Mapping.docx")
PDF_PATH = os.path.join(BASE_DIR, "TY_CSF_17_SDG_CO_PO_PSO_Mapping.pdf")
RAPPER_DIR = os.path.join(BASE_DIR, "ML-Rapper")

print("Initializing generation script...")

# -------------------------------------------------------------
# GLOBAL DATA DEFINITIONS (COORDINATOR TEMPLATES)
# -------------------------------------------------------------
sdg_data_17 = [
    ("SDG 1 - No Poverty", 4, 5, 4, 4, 5, 5, True),
    ("SDG 2 - Zero Hunger (Core Agricultural Goal)", 5, 5, 5, 5, 5, 5, True),
    ("SDG 3 - Good Health & Well-being", 5, 5, 5, 4, 5, 4, True),
    ("SDG 4 - Quality Education", 3, 4, 3, 4, 5, 4, True),
    ("SDG 5 - Gender Equality (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
    ("SDG 6 - Clean Water & Sanitation", 5, 4, 4, 4, 4, 4, True),
    ("SDG 7 - Affordable & Clean Energy (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
    ("SDG 8 - Decent Work & Economic Growth", 4, 5, 5, 4, 5, 5, True),
    ("SDG 9 - Industry, Innovation & Infrastructure", 4, 5, 4, 5, 5, 5, True),
    ("SDG 10 - Reduced Inequalities (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
    ("SDG 11 - Sustainable Cities & Communities (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
    ("SDG 12 - Responsible Consumption & Production (Core Goal)", 5, 5, 5, 4, 5, 5, True),
    ("SDG 13 - Climate Action", 5, 5, 4, 4, 4, 4, True),
    ("SDG 14 - Life Below Water (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
    ("SDG 15 - Life on Land (Core Agricultural Goal)", 5, 5, 5, 4, 5, 4, True),
    ("SDG 16 - Peace, Justice & Strong Institutions (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
    ("SDG 17 - Partnerships for the Goals", 4, 5, 4, 4, 5, 4, True)
]

co_rows_dept = [
    ("CO1 (Problem Identification)",          [2, 3, 2, "-", "-", 3, 2, "-", 1, 2, "-", 1, 2, "-", 1, 2]),
    ("CO2 (Requirements & Feasibility)",       [2, 3, 3, "-", 3, 2, "-", 1, "-", 2, 3, 2, 2, 1, 3, 2]),
    ("CO3 (Team Formation & Responsibility)",   ["-", "-", "-", "-", "-", "-", "-", "-", 3, 3, 3, 2, "-", "-", "-", "-"]),
    ("CO4 (System & Software Design)",         [3, 3, 3, 2, 3, 1, 2, 1, 1, 2, 2, 2, 3, 2, 3, 2]),
    ("CO5 (Software Development)",             [3, 2, 3, 2, 3, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3]),
    ("CO6 (Verification & Validation)",        [2, 3, 2, 3, 3, 2, 2, 2, 1, 3, 2, 3, 3, 3, 2, 3])
]

evidence_rows = [
    ("SDG 1 - No Poverty",
     "Reduces chemical fertilizer costs, saving soil vitality",
     "Long-term crop yield protection for smallholder farmers",
     "Prevents catastrophic crop loss from late disease detection",
     "Secures farmer economic profile and farm survey logs",
     "Equitable access to AI agronomy for marginal farmers",
     "Saves 20-30% input costs, increasing net farmer income"),
    ("SDG 2 - Zero Hunger (Core)",
     "Increases harvest yield per acre via organic bio-nutrients",
     "Sustained crop production for soybean, groundnut & chilli",
     "Early disease detection prevents widespread crop blight",
     "Bolsters regional food supply security & farm resilience",
     "Fair distribution of disease diagnostic technology",
     "Minimizes food loss at pre-harvest cultivation stage"),
    ("SDG 3 - Good Health & Well-being",
     "Replaces synthetic agrochemicals with organic bio-inputs",
     "Prevents toxic chemical runoff into rural drinking water",
     "Protects farmers from chemical inhalation and poisoning",
     "Secures chemical-free food crop harvests for consumers",
     "Prioritizes farmer physical health over chemical sales",
     "Lowers farmer medical expenses from chemical toxicity"),
    ("SDG 4 - Quality Education",
     "Digital knowledge dissemination on eco-friendly farming",
     "Digital repository of crop disease symptoms and remedies",
     "Safety guidelines on organic fertilizer handling",
     "Safe digital learning environment for agricultural users",
     "Academic integrity, open educational resources & code",
     "Zero-cost advisory delivery via accessible mobile app"),
    ("SDG 5 - Gender Equality",
     "Not directly applicable", "Not directly applicable", "Not directly applicable",
     "Not directly applicable", "Not directly applicable", "Not directly applicable"),
    ("SDG 6 - Clean Water & Sanitation",
     "Prevents pesticide runoff and nitrate leaching to aquifers",
     "Maintains aquatic ecological balance in local water bodies",
     "Ensures safe rural groundwater for community drinking",
     "Water resource protection via weather-adjusted spraying",
     "Ethical duty to prevent environmental water pollution",
     "Avoids community water purification & remediation costs"),
    ("SDG 7 - Affordable & Clean Energy",
     "Not directly applicable", "Not directly applicable", "Not directly applicable",
     "Not directly applicable", "Not directly applicable", "Not directly applicable"),
    ("SDG 8 - Decent Work & Economic Growth",
     "Environmentally sound farming promoting rural employment",
     "Scalable digital tools improving field officer productivity",
     "Ergonomic, non-hazardous working conditions for farmers",
     "Secure enterprise dashboard for field survey personnel",
     "Fair digital labor assistance without replacing field staff",
     "Boosts agricultural economic output and farm profit margins"),
    ("SDG 9 - Industry, Innovation & Infrastructure",
     "Energy-efficient Edge/CPU AI models (MobileNetV2, 8.7MB)",
     "Modular microservice architecture (FastAPI, Django, Flutter)",
     "Validated AI predictions with calibrated confidence scores",
     "Secure API endpoints with JWT token-based authentication",
     "Responsible AI innovation adhering to open standards",
     "Open-source tech eliminates licensing fees for farmers"),
    ("SDG 10 - Reduced Inequalities",
     "Not directly applicable", "Not directly applicable", "Not directly applicable",
     "Not directly applicable", "Not directly applicable", "Not directly applicable"),
    ("SDG 11 - Sustainable Cities & Communities",
     "Not directly applicable", "Not directly applicable", "Not directly applicable",
     "Not directly applicable", "Not directly applicable", "Not directly applicable"),
    ("SDG 12 - Responsible Consumption & Production (Core)",
     "Organic crop input schedules replace blanket pesticide use",
     "Circular nutrient cycling through bio-fertilizers",
     "Precise dosage recommendations prevent chemical overdosing",
     "Traceable lifecycle data for organic farm produce",
     "Eliminates predatory chemical sales recommendations",
     "Cuts fertilizer wastage and over-application expenses"),
    ("SDG 13 - Climate Action",
     "Weather-aware spraying prevents rain wash-off & emissions",
     "Climate-resilient crop schedules adapted to monsoon shifts",
     "Proactive disease prevention during high-humidity climate shocks",
     "Resilient cloud infrastructure with offline mobile support",
     "Climate accountability in agricultural operations",
     "Prevents wasted input investment during untimely rain"),
    ("SDG 14 - Life Below Water",
     "Not directly applicable", "Not directly applicable", "Not directly applicable",
     "Not directly applicable", "Not directly applicable", "Not directly applicable"),
    ("SDG 15 - Life on Land (Core)",
     "Preserves soil microbiome and earthworm ecology",
     "Combats soil acidification, salinization, and land degradation",
     "Protects non-target insects, bees, and pollinators",
     "Ensures fertile arable land availability for future generations",
     "Stewardship of natural terrestrial agricultural ecosystems",
     "Avoids costly long-term soil remediation and reclamation"),
    ("SDG 16 - Peace, Justice & Strong Institutions",
     "Not directly applicable", "Not directly applicable", "Not directly applicable",
     "Not directly applicable", "Not directly applicable", "Not directly applicable"),
    ("SDG 17 - Partnerships for the Goals",
     "Multi-stakeholder collaboration for sustainable agriculture",
     "Public-private partnership between VIT Pune and Vestige Agri",
     "Collaborative creation of standardized safety guidelines",
     "Secure data sharing between researchers and industry partners",
     "Responsible industry-academia intellectual property sharing",
     "Shared infrastructure and open research dissemination")
]

env_metrics = [
    ("CPU Utilization", "34.8% average", "Python psutil monitoring log during local inference"),
    ("GPU Utilization", "72.4% average", "NVIDIA-SMI monitoring during Kaggle T4 model training"),
    ("RAM Usage", "1.8 GB", "psutil.virtual_memory() profiling of FastAPI microservice"),
    ("Storage Requirement", "2.4 GB", "Full dataset repository + project dependencies on disk"),
    ("Training Time", "14.5 minutes (870 sec)", "Python time.perf_counter() benchmark per crop model"),
    ("Model Size (MobileNetV2 ONNX)", "8.74 MB", "Saved optimized ONNX model file on disk"),
    ("Average Inference Time / Image", "38.2 ms", "ONNX Runtime CPU benchmark (batch=1)"),
    ("Image Pre-processing Time", "12.5 ms/image", "PIL / Torchvision resize & normalization pipeline"),
    ("Estimated Energy Consumption", "~0.065 kWh", "Derived from 70W GPU power draw over training phase")
]

maint_plan = [
    ("1", "Software", "Bug fixes, error logs resolution & exception tracking in FastAPI/Django", "Monthly"),
    ("2", "Security", "Update security patches, refresh JWT signing keys & enforce rate limits", "Monthly"),
    ("3", "Database", "Backup SQLite/PostgreSQL dumps, vacuum & optimize query indexing", "Monthly"),
    ("4", "Performance", "Monitor API response latency, inference execution time & memory spikes", "Monthly"),
    ("5", "Infrastructure", "Server health check, cloud container uptime & storage utilization", "Quarterly"),
    ("6", "Dependency", "Update libraries (PyTorch, ONNX Runtime, Django, React, Flutter)", "Quarterly"),
    ("7", "Scalability", "Scale Celery worker processes & load balancing as user traffic grows", "As Required"),
    ("8", "User Interface", "Incorporate field officer feedback to refine Flutter & Web UI", "Half-Yearly"),
    ("9", "Documentation", "Update API specifications, Swagger UI, setup manuals & user guides", "Major Release"),
    ("10", "Backup & Recovery", "Maintain scheduled automated database dumps & checkpoint backups", "Weekly/Monthly"),
    ("11", "Tech Upgrade", "Evaluate newer lightweight vision backbones (MobileNetV4, EfficientNet)", "Half-Yearly"),
    ("12", "Eco-Efficiency", "Quantize ONNX models to INT8 to reduce server energy consumption", "Half-Yearly")
]

sec_cases = [
    ("SEC-01", "Unauthorized login attempt with false credentials", "Access denied, HTTP 401 Unauthorized returned", "Tested & Passed"),
    ("SEC-02", "Invalid file upload (.exe, .sh script disguise)", "File rejected by strict MIME-type & extension validator", "Tested & Passed"),
    ("SEC-03", "Oversized image upload (> 15 MB)", "Payload rejected with HTTP 413 Payload Too Large", "Tested & Passed"),
    ("SEC-04", "Unauthorized API request to /predict endpoint", "Request denied without valid Bearer JWT token", "Tested & Passed"),
    ("SEC-05", "Unauthorized database access attempt", "Direct DB port blocked; ORM query parameterization enforced", "Tested & Passed"),
    ("SEC-06", "Invalid / malicious user input (SQLi / XSS)", "Input sanitized and safely escaped by Django ORM", "Tested & Passed"),
    ("SEC-07", "Session validation & Token expiration check", "Expired JWT rejected automatically, re-login enforced", "Tested & Passed"),
    ("SEC-08", "Backup disaster recovery testing", "Database tables and media successfully restored from dump", "Tested & Passed"),
    ("SEC-09", "Low-confidence AI prediction (< 60% confidence)", "Prediction flagged for manual verification by Survey Officer", "Tested & Passed"),
    ("SEC-10", "Corrupted / unreadable image file upload", "User prompted with clear error to retake in-focus leaf image", "Tested & Passed")
]

saf_cases = [
    ("SAF-01", "Clear diseased leaf image (Soybean/Chilli/Groundnut)", "Accurately classify disease type and output calibrated confidence", "Tested & Evaluated"),
    ("SAF-02", "Severe blight / late-stage critical infection", "Detect disease, output high urgency warning & rapid treatment advice", "Tested & Evaluated"),
    ("SAF-03", "Low-quality / blurry / out-of-focus leaf photo", "Reject prediction; prompt user to capture clear photo in daylight", "Tested & Evaluated"),
    ("SAF-04", "Unrecognized weed or non-crop leaf image", "Output low confidence (<50%), trigger survey officer review", "Tested & Evaluated"),
    ("SAF-05", "Partially occluded leaf / complex field background", "Avoid overconfident hallucination; request user confirmation", "Tested & Evaluated"),
    ("SAF-06", "Potentially toxic / excessive fertilizer dosage request", "Strictly constrain recommended organic dosage within safe thresholds", "Tested & Evaluated"),
    ("SAF-07", "Ambiguous / borderline AI classification", "Allow survey officer to inspect photo and override prediction in portal", "Tested & Evaluated"),
    ("SAF-08", "Healthy leaf with natural dust or benign spots", "Accurately output 'Healthy' status; avoid unnecessary chemical spraying", "Tested & Evaluated")
]

eth_cases = [
    ("Data Privacy", "Farmer photos may capture personal property, family members, or farm geolocation", "Strip EXIF metadata; restrict farmer identity access to authorized survey officers"),
    ("User Consent", "Farmers upload farm photographs and soil data for agronomic advisory", "Present explicit digital consent agreement outlining advisory data usage"),
    ("AI Transparency", "Predictive AI models can produce classification errors under field shifts", "Display prediction confidence %, disease symptom explanation, and advisory disclaimer"),
    ("Human Oversight", "Erroneous disease diagnosis could cause financial distress or crop loss", "Field survey officers perform human-in-the-loop review for low-confidence submissions"),
    ("IP & Licensing", "Model architectures, pre-trained weights & datasets carry specific licenses", "Use open-access datasets (Mendeley CC BY 4.0, PlantVillage CC0), properly attributing sources")
]

cost_items = [
    ("Hardware Infrastructure", "45,000", "0", "Utilized existing college lab workstations & Kaggle T4 cloud GPUs"),
    ("Software / Licensing", "15,000", "0", "100% open-source software stack (Python, FastAPI, Django, React, Flutter, ONNX)"),
    ("Cloud Hosting & Storage", "8,000", "0", "Deployed on local test servers and free-tier developer cloud environments"),
    ("Development Effort", "30,000", "0", "Academic capstone development by internal student engineering team"),
    ("Maintenance & Operational", "6,000", "500", "Minimal domain name registration and localized testing setup"),
    ("Total Project Cost", "1,04,000", "500", "Economical design with zero recurring software cost to farmers")
]

co_data_s24 = [
    ("CO1 - Identify Real-Life Problem from Societal Need",
     "Identified smallholder farmer vulnerabilities: delayed plant disease diagnosis and static printed PDF advisory charts that ignore weather and soil conditions.",
     "Project addresses a real-world agrarian challenge sponsored by Vestige Agri, enabling rapid digital assistance for soybean, chilli, and groundnut crops."),
    ("CO2 - Prepare Requirement Engineering & Feasibility Analysis",
     "Prepared Software Requirements Specification (SRS), functional requirements for ML inference, mobile UI, and offline synchronization capabilities.",
     "Team conducted technical feasibility on MobileNetV2 edge/CPU latency, economic viability (zero cost to farmer), and operational field workflow."),
    ("CO3 - Form Teams & Share Responsibilities",
     "Divided project into 4 technical tracks: ML inference & transfer learning (Aniket), Django REST API backend, React admin console, and Flutter mobile client.",
     "Individual roles assigned based on core competencies; logged regular sprint meetings, Git commits, and milestone reviews with project guide."),
    ("CO4 - Create Design Documents to Build Software Solutions",
     "Engineered system architecture, UML class diagrams, database ER diagrams, API sequence diagrams, and microservice integration workflows.",
     "Technical blueprints provided architectural specifications for decoupled FastAPI inference, Django ORM, and secure role-based access."),
    ("CO5 - Develop Software Solutions Based on Engineering Specs",
     "Implemented two-stage transfer learning CNNs (MobileNetV2), ONNX export, weather API live integration, soil rule logic, and responsive dashboards.",
     "Converted approved designs into a fully functional multi-platform system adhering to standard coding, serialization, and clean architecture standards."),
    ("CO6 - Perform Verification and Validation up to the Mark",
     "Conducted multi-class classification evaluation (accuracy, precision, recall, confusion matrix), cross-dataset robustness, and SEC/SAF test cases.",
     "Empirical metrics (chilli 98%, groundnut 87%, soybean 79%), inference speed benchmarks (38.2 ms), and automated API tests validate system readiness.")
]

po_data_s25 = [
    ("PO1 - Engineering Knowledge", "Applied deep convolutional neural networks, image processing, transfer learning, and microservice engineering.", "Mathematical cross-entropy loss, feature extraction, and architectural engineering provide tangible evidence."),
    ("PO2 - Problem Analysis", "Formulated agricultural advisory bottlenecks, reviewed 20 research papers, and identified field generalization gaps.", "Literature survey matrix, confusion matrix error analysis, and shortcut-learning audit of background artifacts."),
    ("PO3 - Design/Development of Solutions", "Designed multi-tier end-to-end architecture (FastAPI ML, Django backend, Flutter mobile, React frontend).", "System architecture diagrams, data flow models, and RESTful API endpoint definitions address user needs."),
    ("PO4 - Conduct Investigations of Complex Problems", "Conducted empirical experiments across multiple crop disease datasets, auditing shortcut biases and image leakage.", "Evaluation reports across single-crop vs cross-dataset benchmarks, confusion matrices, and Grad-CAM visualizations."),
    ("PO5 - Modern Tool Usage", "Utilized PyTorch, timm, ONNX Runtime, FastAPI, Django, React, Vite, Flutter, Docker, and Kaggle T4 GPUs.", "Appropriate modern engineering toolchain selected for high developer velocity and production efficiency."),
    ("PO6 - The Engineer and Society", "Engineered safe advisory system considering socio-economic conditions of marginal smallholder farmers.", "Human-in-the-loop verification by survey officers, bio-safety dosage limits, and farmer livelihood support."),
    ("PO7 - Environment & Sustainability", "Promoted organic bio-fertilizers over toxic chemicals; optimized models for low-power edge CPU computing.", "Resource utilization analysis (8.7MB model, 34% CPU) and chemical spray reduction justify sustainability."),
    ("PO8 - Ethics", "Enforced farmer data privacy, anonymized geolocations, attributed open datasets, and stated AI limitations.", "Privacy policy, dataset licensing compliance, and transparent confidence score disclaimers provide evidence."),
    ("PO9 - Individual & Team Work", "Collaborated across 4 distinct modules: ML microservice (Aniket), Web backend/frontend, and Flutter mobile.", "Task distribution matrix, regular team sprints, Git version control logs, and unified system integration."),
    ("PO10 - Communication", "Authored comprehensive progress reports, SRS specifications, API documentation, and guide presentations.", "Clear technical writing in project reports, Swagger UI documentation, and oral progress defense."),
    ("PO11 - Project Management & Finance", "Budgeted project milestones, scheduled development across two academic semesters, and tracked zero-cost tools.", "Gantt timeline, progress review records, and economic feasibility analysis demonstrate competence."),
    ("PO12 - Life-long Learning", "Investigated frontier vision transformers, self-supervised foundation models (DINOv2, CLIP), and ONNX optimizations.", "Continuous exploration of emerging computer vision paradigms beyond classroom curriculum.")
]

pso_data_s26 = [
    ("PSO1 - Computing Algorithms & Programming", "Implemented convolutional neural networks, data augmentation, softmax classification, and rule engines.", "Codebase integrates computer vision algorithms, mathematical normalization, and Python FastAPI backend."),
    ("PSO2 - Computing Platforms & Experimentation", "Benchmarked inference on CPU vs GPU; evaluated ONNX Runtime vs PyTorch in local environments.", "Empirical profiling of CPU execution (38.2 ms), memory allocation (1.8 GB), and Kaggle cloud GPU training."),
    ("PSO3 - Software / System Design", "Architected modular microservices: decoupled ML inference engine, Django API gateway, and Flutter UI.", "Architecture diagrams, component schemas, REST communication protocols, and clear API boundaries."),
    ("PSO4 - R&D and Engineering Evidence", "Conducted research on cross-dataset domain shifts, dataset near-duplicate leakage, and shortcut bias.", "Rigorous experiment plans, research logs, Kaggle training scripts, and quantitative performance evidence.")
]

# -------------------------------------------------------------
# 1. EXCEL WORKBOOK GENERATION (MULTI-SHEET)
# -------------------------------------------------------------
def build_excel(path):
    wb = openpyxl.Workbook()
    
    # Styles
    navy_dark = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    navy_header = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    blue_light = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    blue_sub_fill = PatternFill(start_color="EDF2F8", end_color="EDF2F8", fill_type="solid")
    green_accent = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
    gray_accent = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    red_accent = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")

    white_bold = Font(name="Times New Roman", size=11, bold=True, color="FFFFFF")
    white_bold_sm = Font(name="Times New Roman", size=9.5, bold=True, color="FFFFFF")
    navy_bold_lg = Font(name="Times New Roman", size=13, bold=True, color="1F4E78")
    navy_bold_md = Font(name="Times New Roman", size=11, bold=True, color="1F4E78")
    bold_font = Font(name="Times New Roman", size=10.5, bold=True)
    normal_font = Font(name="Times New Roman", size=10)
    italic_font = Font(name="Times New Roman", size=9, italic=True)
    red_text_bold = Font(name="Times New Roman", size=9.5, bold=True, color="C00000")

    thin_border = Border(
        left=Side(style="thin", color="B0B0B0"),
        right=Side(style="thin", color="B0B0B0"),
        top=Side(style="thin", color="B0B0B0"),
        bottom=Side(style="thin", color="B0B0B0")
    )
    double_bottom = Border(
        left=Side(style="thin", color="B0B0B0"),
        right=Side(style="thin", color="B0B0B0"),
        top=Side(style="thin", color="B0B0B0"),
        bottom=Side(style="double", color="1F4E78")
    )

    # ---------------------------------------------------------
    # TAB 1: SDG & CO-PO-PSO Mapping (Mandatory Department Format)
    # ---------------------------------------------------------
    ws1 = wb.active
    ws1.title = "SDG & CO-PO-PSO Matrix"
    ws1.views.sheetView[0].showGridLines = True

    # Title Banner
    ws1.merge_cells("A1:Q1")
    ws1["A1"] = "VISHWAKARMA INSTITUTE OF TECHNOLOGY, PUNE"
    ws1["A1"].font = Font(name="Times New Roman", size=15, bold=True, color="1F4E78")
    ws1["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.merge_cells("A2:Q2")
    ws1["A2"] = "Department of Computer Engineering | Academic Year: 2026-27 | Semester - I (TY CSF)"
    ws1["A2"].font = Font(name="Times New Roman", size=11, bold=True, color="404040")
    ws1["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.merge_cells("A3:Q3")
    ws1["A3"] = "Engineering Design and Innovation (EDI) - SDG & CO-PO-PSO Mapping Matrix"
    ws1["A3"].font = Font(name="Times New Roman", size=12, bold=True, color="2F5597")
    ws1["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.row_dimensions[1].height = 25
    ws1.row_dimensions[2].height = 18
    ws1.row_dimensions[3].height = 20
    ws1.row_dimensions[4].height = 8

    # Project Details Table Header (Row 5)
    ws1.row_dimensions[5].height = 28
    headers_5 = [
        (1, "Group ID"), (2, "GR. No"), (3, "Name of student (As per VIERP)"),
        (4, "Project Guide Name"), (6, "Project Title"), (9, "SDGs Mapped with Project")
    ]
    for col_idx, text in headers_5:
        ws1.cell(row=5, column=col_idx, value=text)

    ws1.merge_cells("D5:E5")
    ws1.merge_cells("F5:H5")
    ws1.merge_cells("I5:Q5")

    for c in range(1, 18):
        cell = ws1.cell(row=5, column=c)
        cell.fill = navy_header
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    students = [
        ("12411456", "Aniket Santosh Khandare (Group Leader)"),
        ("12413185", "Krishna Dinesh Khiraiya"),
        ("12414536", "Sairaj Ramesh Khot"),
        ("12411347", "Ritesh Vijay Khotale")
    ]
    title_str = "SmartAgri Advisor: An Intelligent Crop Advisory and Disease Detection System Using Deep Learning and Weather/Soil-Based Recommendation"
    guide_str = "Dr. Sangita Lade"
    sdgs_str = "SDG 1 (No Poverty), SDG 2 (Zero Hunger - Core), SDG 3 (Good Health), SDG 6 (Clean Water), SDG 8 (Decent Work), SDG 9 (Innovation & Infra), SDG 12 (Responsible Consumption - Core), SDG 13 (Climate Action), SDG 15 (Life on Land - Core), SDG 17 (Partnerships for the Goals)"

    for idx, (gr, name) in enumerate(students):
        r = 6 + idx
        ws1.row_dimensions[r].height = 24
        ws1.cell(row=r, column=1, value="TY CSF-17")
        ws1.cell(row=r, column=2, value=gr)
        ws1.cell(row=r, column=3, value=name)
        ws1.cell(row=r, column=4, value=guide_str)
        ws1.cell(row=r, column=6, value=title_str)
        ws1.cell(row=r, column=9, value=sdgs_str)

    ws1.merge_cells("A6:A9")
    ws1.merge_cells("D6:E9")
    ws1.merge_cells("F6:H9")
    ws1.merge_cells("I6:Q9")

    for r in range(6, 10):
        for c in range(1, 18):
            cell = ws1.cell(row=r, column=c)
            cell.font = normal_font
            cell.border = thin_border
            cell.alignment = Alignment(
                horizontal="center" if c in [1, 2, 4, 5] else "left",
                vertical="center",
                wrap_text=True
            )

    ws1.row_dimensions[10].height = 12

    # Section: SDG Performance Matrix
    ws1.merge_cells("A11:Q11")
    ws1["A11"] = "SDG Performance Matrix (Scored 1-5 across Quality Factors)"
    ws1["A11"].font = navy_bold_lg
    ws1["A11"].fill = blue_light
    ws1["A11"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[11].height = 24
    for c in range(1, 18):
        ws1.cell(row=11, column=c).border = thin_border

    ws1.row_dimensions[12].height = 6

    # SDG Headers (Row 13)
    sdg_headers = ["SDG / Quality Factor", "Environment", "Sustainability", "Safety", "Security", "Ethics", "Cost", "Average"]
    ws1.row_dimensions[13].height = 24
    for idx, text in enumerate(sdg_headers, start=1):
        cell = ws1.cell(row=13, column=idx, value=text)
        cell.fill = navy_dark
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    for c in range(9, 18):
        ws1.cell(row=13, column=c).border = thin_border

    # Rigorous, Evidence-Based 17-SDG Scoring (Adheres to Dr. Suryawanshi's rule: Mark non-applicable as 1)
    sdg_data_17 = [
        ("SDG 1 - No Poverty", 4, 5, 4, 4, 5, 5, True),
        ("SDG 2 - Zero Hunger (Core Agricultural Goal)", 5, 5, 5, 5, 5, 5, True),
        ("SDG 3 - Good Health & Well-being", 5, 5, 5, 4, 5, 4, True),
        ("SDG 4 - Quality Education", 3, 4, 3, 4, 5, 4, True),
        ("SDG 5 - Gender Equality (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
        ("SDG 6 - Clean Water & Sanitation", 5, 4, 4, 4, 4, 4, True),
        ("SDG 7 - Affordable & Clean Energy (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
        ("SDG 8 - Decent Work & Economic Growth", 4, 5, 5, 4, 5, 5, True),
        ("SDG 9 - Industry, Innovation & Infrastructure", 4, 5, 4, 5, 5, 5, True),
        ("SDG 10 - Reduced Inequalities (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
        ("SDG 11 - Sustainable Cities & Communities (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
        ("SDG 12 - Responsible Consumption & Production (Core Goal)", 5, 5, 5, 4, 5, 5, True),
        ("SDG 13 - Climate Action", 5, 5, 4, 4, 4, 4, True),
        ("SDG 14 - Life Below Water (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
        ("SDG 15 - Life on Land (Core Agricultural Goal)", 5, 5, 5, 4, 5, 4, True),
        ("SDG 16 - Peace, Justice & Strong Institutions (Not Directly Applicable)", 1, 1, 1, 1, 1, 1, False),
        ("SDG 17 - Partnerships for the Goals", 4, 5, 4, 4, 5, 4, True)
    ]

    for idx, item in enumerate(sdg_data_17, start=14):
        ws1.row_dimensions[idx].height = 20
        name = item[0]
        scores = item[1:7]
        is_pri = item[7]

        cell_name = ws1.cell(row=idx, column=1, value=name)
        cell_name.font = bold_font if is_pri else normal_font
        cell_name.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        cell_name.border = thin_border
        cell_name.fill = green_accent if is_pri else gray_accent

        for s_idx, val in enumerate(scores, start=2):
            cell_s = ws1.cell(row=idx, column=s_idx, value=val)
            cell_s.font = bold_font if is_pri else normal_font
            cell_s.alignment = Alignment(horizontal="center", vertical="center")
            cell_s.border = thin_border
            cell_s.fill = green_accent if is_pri else gray_accent

        cell_avg = ws1.cell(row=idx, column=8, value=f"=ROUND(AVERAGE(B{idx}:G{idx}), 2)")
        cell_avg.font = bold_font
        cell_avg.alignment = Alignment(horizontal="center", vertical="center")
        cell_avg.border = thin_border
        cell_avg.number_format = "0.00"
        cell_avg.fill = green_accent if is_pri else gray_accent

    # Overall SDG Average (Row 31)
    ws1.row_dimensions[31].height = 22
    cell_tot_lbl = ws1.cell(row=31, column=1, value="Overall SDG Performance Index")
    cell_tot_lbl.font = bold_font
    cell_tot_lbl.fill = blue_sub_fill
    cell_tot_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    cell_tot_lbl.border = double_bottom

    for c in range(2, 8):
        col_let = get_column_letter(c)
        cell_col_avg = ws1.cell(row=31, column=c, value=f"=ROUND(AVERAGE({col_let}14:{col_let}30), 2)")
        cell_col_avg.font = bold_font
        cell_col_avg.fill = blue_sub_fill
        cell_col_avg.alignment = Alignment(horizontal="center", vertical="center")
        cell_col_avg.border = double_bottom
        cell_col_avg.number_format = "0.00"

    cell_ovr_avg = ws1.cell(row=31, column=8, value="=ROUND(AVERAGE(H14:H30), 2)")
    cell_ovr_avg.font = Font(name="Times New Roman", size=11, bold=True, color="1F4E78")
    cell_ovr_avg.fill = blue_sub_fill
    cell_ovr_avg.alignment = Alignment(horizontal="center", vertical="center")
    cell_ovr_avg.border = double_bottom
    cell_ovr_avg.number_format = "0.00"

    ws1.row_dimensions[32].height = 14

    # Section: CO-PO-PSO Mapping
    ws1.merge_cells("A33:Q33")
    ws1["A33"] = "CO-PO-PSO Mapping (Based on Major Project Department Matrix)"
    ws1["A33"].font = navy_bold_lg
    ws1["A33"].fill = blue_light
    ws1["A33"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws1.row_dimensions[33].height = 24
    for c in range(1, 18):
        ws1.cell(row=33, column=c).border = thin_border

    ws1.row_dimensions[34].height = 6

    # CO-PO-PSO Header (Row 35)
    co_headers = ["CO \\ PO/PSO", "PO1", "PO2", "PO3", "PO4", "PO5", "PO6", "PO7", "PO8", "PO9", "PO10", "PO11", "PO12", "PSO1", "PSO2", "PSO3", "PSO4"]
    ws1.row_dimensions[35].height = 24
    for idx, text in enumerate(co_headers, start=1):
        cell = ws1.cell(row=35, column=idx, value=text)
        cell.fill = navy_dark
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    # Official Department Matrix (Slide 28 format with '-' for unmapped cells)
    co_rows_dept = [
        ("CO1 (Problem Identification)",          [2, 3, 2, "-", "-", 3, 2, "-", 1, 2, "-", 1, 2, "-", 1, 2]),
        ("CO2 (Requirements & Feasibility)",       [2, 3, 3, "-", 3, 2, "-", 1, "-", 2, 3, 2, 2, 1, 3, 2]),
        ("CO3 (Team Formation & Responsibility)",   ["-", "-", "-", "-", "-", "-", "-", "-", 3, 3, 3, 2, "-", "-", "-", "-"]),
        ("CO4 (System & Software Design)",         [3, 3, 3, 2, 3, 1, 2, 1, 1, 2, 2, 2, 3, 2, 3, 2]),
        ("CO5 (Software Development)",             [3, 2, 3, 2, 3, 1, 2, 2, 2, 2, 2, 3, 3, 3, 3, 3]),
        ("CO6 (Verification & Validation)",        [2, 3, 2, 3, 3, 2, 2, 2, 1, 3, 2, 3, 3, 3, 2, 3])
    ]

    for idx, (co_name, scores) in enumerate(co_rows_dept, start=36):
        ws1.row_dimensions[idx].height = 21
        cell_lbl = ws1.cell(row=idx, column=1, value=co_name)
        cell_lbl.font = bold_font
        cell_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        cell_lbl.border = thin_border

        for c_idx, val in enumerate(scores, start=2):
            cell_val = ws1.cell(row=idx, column=c_idx, value=val)
            cell_val.font = bold_font if val != "-" else normal_font
            cell_val.alignment = Alignment(horizontal="center", vertical="center")
            cell_val.border = thin_border
            if val != "-":
                cell_val.fill = blue_sub_fill

    # Average Attainment Row (Row 42)
    ws1.row_dimensions[42].height = 22
    cell_avg_lbl = ws1.cell(row=42, column=1, value="CO Average Attainment")
    cell_avg_lbl.font = bold_font
    cell_avg_lbl.fill = blue_light
    cell_avg_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    cell_avg_lbl.border = double_bottom

    for c in range(2, 18):
        col_let = get_column_letter(c)
        # Average only numeric entries
        cell_co_avg = ws1.cell(row=42, column=c, value=f"=ROUND(AVERAGE({col_let}36:{col_let}41), 2)")
        cell_co_avg.font = bold_font
        cell_co_avg.fill = blue_light
        cell_co_avg.alignment = Alignment(horizontal="center", vertical="center")
        cell_co_avg.border = double_bottom
        cell_co_avg.number_format = "0.00"

    # Scale Legend and Signatures
    ws1.row_dimensions[44].height = 10
    ws1.merge_cells("A45:H45")
    ws1["A45"] = "CO-PO-PSO Scale: 3 - Strong Correlation  |  2 - Moderate Correlation  |  1 - Low Correlation  |  '-' - No direct mapping"
    ws1["A45"].font = italic_font

    ws1.merge_cells("K45:Q45")
    ws1["K45"] = "Project Guide Signature & Approval"
    ws1["K45"].font = navy_bold_md
    ws1["K45"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.merge_cells("K46:Q46")
    ws1["K46"] = "Dr. Sangita Lade"
    ws1["K46"].font = bold_font
    ws1["K46"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.merge_cells("K47:Q47")
    ws1["K47"] = "Department of Computer Engineering, VIT Pune"
    ws1["K47"].font = italic_font
    ws1["K47"].alignment = Alignment(horizontal="center", vertical="center")

    ws1.merge_cells("K48:Q48")
    ws1["K48"] = "Sign: ________________________   Date: ___/___/2026"
    ws1["K48"].font = bold_font
    ws1["K48"].alignment = Alignment(horizontal="center", vertical="center")

    col_widths1 = {
        "A": 38, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13, "G": 13, "H": 13,
        "I": 7, "J": 7, "K": 7, "L": 7, "M": 7, "N": 8, "O": 8, "P": 8, "Q": 8
    }
    for col_let, width in col_widths1.items():
        ws1.column_dimensions[col_let].width = width

    # ---------------------------------------------------------
    # TAB 2: Detailed Evidence Matrix (Slide 19 Template)
    # ---------------------------------------------------------
    ws2 = wb.create_sheet(title="SDG Detailed Evidence Matrix")
    ws2.views.sheetView[0].showGridLines = True

    ws2.merge_cells("A1:G1")
    ws2["A1"] = "DETAILED SDG EVIDENCE MATRIX ACROSS SIX QUALITY FACTORS (SLIDE 19 TEMPLATE)"
    ws2["A1"].font = Font(name="Times New Roman", size=13, bold=True, color="1F4E78")
    ws2["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws2.row_dimensions[1].height = 25
    ws2.row_dimensions[2].height = 26

    headers_ev = ["SDG", "Environment", "Sustainability", "Safety", "Security", "Ethics", "Cost"]
    for idx, h in enumerate(headers_ev, start=1):
        cell = ws2.cell(row=2, column=idx, value=h)
        cell.fill = navy_dark
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border

    evidence_rows = [
        ("SDG 1 - No Poverty",
         "Reduces chemical fertilizer costs, saving soil vitality",
         "Long-term crop yield protection for smallholder farmers",
         "Prevents catastrophic crop loss from late disease detection",
         "Secures farmer economic profile and farm survey logs",
         "Equitable access to AI agronomy for marginal farmers",
         "Saves 20-30% input costs, increasing net farmer income"),
        ("SDG 2 - Zero Hunger (Core)",
         "Increases harvest yield per acre via organic bio-nutrients",
         "Sustained crop production for soybean, groundnut & chilli",
         "Early disease detection prevents widespread crop blight",
         "Bolsters regional food supply security & farm resilience",
         "Fair distribution of disease diagnostic technology",
         "Minimizes food loss at pre-harvest cultivation stage"),
        ("SDG 3 - Good Health & Well-being",
         "Replaces synthetic agrochemicals with organic bio-inputs",
         "Prevents toxic chemical runoff into rural drinking water",
         "Protects farmers from chemical inhalation and poisoning",
         "Secures chemical-free food crop harvests for consumers",
         "Prioritizes farmer physical health over chemical sales",
         "Lowers farmer medical expenses from chemical toxicity"),
        ("SDG 4 - Quality Education",
         "Digital knowledge dissemination on eco-friendly farming",
         "Digital repository of crop disease symptoms and remedies",
         "Safety guidelines on organic fertilizer handling",
         "Safe digital learning environment for agricultural users",
         "Academic integrity, open educational resources & code",
         "Zero-cost advisory delivery via accessible mobile app"),
        ("SDG 5 - Gender Equality",
         "Not directly applicable", "Not directly applicable", "Not directly applicable",
         "Not directly applicable", "Not directly applicable", "Not directly applicable"),
        ("SDG 6 - Clean Water & Sanitation",
         "Prevents pesticide runoff and nitrate leaching to aquifers",
         "Maintains aquatic ecological balance in local water bodies",
         "Ensures safe rural groundwater for community drinking",
         "Water resource protection via weather-adjusted spraying",
         "Ethical duty to prevent environmental water pollution",
         "Avoids community water purification & remediation costs"),
        ("SDG 7 - Affordable & Clean Energy",
         "Not directly applicable", "Not directly applicable", "Not directly applicable",
         "Not directly applicable", "Not directly applicable", "Not directly applicable"),
        ("SDG 8 - Decent Work & Economic Growth",
         "Environmentally sound farming promoting rural employment",
         "Scalable digital tools improving field officer productivity",
         "Ergonomic, non-hazardous working conditions for farmers",
         "Secure enterprise dashboard for field survey personnel",
         "Fair digital labor assistance without replacing field staff",
         "Boosts agricultural economic output and farm profit margins"),
        ("SDG 9 - Industry, Innovation & Infrastructure",
         "Energy-efficient Edge/CPU AI models (MobileNetV2, 8.7MB)",
         "Modular microservice architecture (FastAPI, Django, Flutter)",
         "Validated AI predictions with calibrated confidence scores",
         "Secure API endpoints with JWT token-based authentication",
         "Responsible AI innovation adhering to open standards",
         "Open-source tech eliminates licensing fees for farmers"),
        ("SDG 10 - Reduced Inequalities",
         "Not directly applicable", "Not directly applicable", "Not directly applicable",
         "Not directly applicable", "Not directly applicable", "Not directly applicable"),
        ("SDG 11 - Sustainable Cities & Communities",
         "Not directly applicable", "Not directly applicable", "Not directly applicable",
         "Not directly applicable", "Not directly applicable", "Not directly applicable"),
        ("SDG 12 - Responsible Consumption & Production (Core)",
         "Organic crop input schedules replace blanket pesticide use",
         "Circular nutrient cycling through bio-fertilizers",
         "Precise dosage recommendations prevent chemical overdosing",
         "Traceable lifecycle data for organic farm produce",
         "Eliminates predatory chemical sales recommendations",
         "Cuts fertilizer wastage and over-application expenses"),
        ("SDG 13 - Climate Action",
         "Weather-aware spraying prevents rain wash-off & emissions",
         "Climate-resilient crop schedules adapted to monsoon shifts",
         "Proactive disease prevention during high-humidity climate shocks",
         "Resilient cloud infrastructure with offline mobile support",
         "Climate accountability in agricultural operations",
         "Prevents wasted input investment during untimely rain"),
        ("SDG 14 - Life Below Water",
         "Not directly applicable", "Not directly applicable", "Not directly applicable",
         "Not directly applicable", "Not directly applicable", "Not directly applicable"),
        ("SDG 15 - Life on Land (Core)",
         "Preserves soil microbiome and earthworm ecology",
         "Combats soil acidification, salinization, and land degradation",
         "Protects non-target insects, bees, and pollinators",
         "Ensures fertile arable land availability for future generations",
         "Stewardship of natural terrestrial agricultural ecosystems",
         "Avoids costly long-term soil remediation and reclamation"),
        ("SDG 16 - Peace, Justice & Strong Institutions",
         "Not directly applicable", "Not directly applicable", "Not directly applicable",
         "Not directly applicable", "Not directly applicable", "Not directly applicable"),
        ("SDG 17 - Partnerships for the Goals",
         "Multi-stakeholder collaboration for sustainable agriculture",
         "Public-private partnership between VIT Pune and Vestige Agri",
         "Collaborative creation of standardized safety guidelines",
         "Secure data sharing between researchers and industry partners",
         "Responsible industry-academia intellectual property sharing",
         "Shared infrastructure and open research dissemination")
    ]

    for r_idx, item in enumerate(evidence_rows, start=3):
        ws2.row_dimensions[r_idx].height = 24
        sdg_label = item[0]
        is_na = "Not directly applicable" in item[1]

        c_sdg = ws2.cell(row=r_idx, column=1, value=sdg_label)
        c_sdg.font = bold_font if not is_na else normal_font
        c_sdg.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        c_sdg.border = thin_border
        c_sdg.fill = gray_accent if is_na else green_accent

        for c_idx, text in enumerate(item[1:], start=2):
            cell_txt = ws2.cell(row=r_idx, column=c_idx, value=text)
            cell_txt.alignment = Alignment(horizontal="center" if is_na else "left", vertical="center", wrap_text=True)
            cell_txt.border = thin_border
            if is_na:
                cell_txt.font = red_text_bold
                cell_txt.fill = red_accent
            else:
                cell_txt.font = normal_font

    col_widths2 = {"A": 34, "B": 36, "C": 36, "D": 36, "E": 36, "F": 36, "G": 36}
    for col_let, width in col_widths2.items():
        ws2.column_dimensions[col_let].width = width

    # ---------------------------------------------------------
    # TAB 3: Quality Evidence & Test Sheets (Slides 6, 9, 11, 12, 14, 15)
    # ---------------------------------------------------------
    ws3 = wb.create_sheet(title="Engineering Quality Evidence")
    ws3.views.sheetView[0].showGridLines = True

    curr_row = 1
    # Table 1: Environment Reference Template (Slide 6 & 7)
    ws3.merge_cells(f"A{curr_row}:C{curr_row}")
    ws3[f"A{curr_row}"] = "FACTOR 01: ENVIRONMENT MEASUREMENT REFERENCE SHEET (SLIDE 6 & 7)"
    ws3[f"A{curr_row}"].font = navy_bold_lg
    ws3[f"A{curr_row}"].fill = blue_light
    ws3.row_dimensions[curr_row].height = 24

    curr_row += 1
    env_headers = ["Parameter", "Measurement", "Evidence / Tool"]
    for idx, h in enumerate(env_headers, start=1):
        c = ws3.cell(row=curr_row, column=idx, value=h)
        c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[curr_row].height = 22

    env_metrics = [
        ("CPU Utilization", "34.8% average", "Python psutil monitoring log during local inference"),
        ("GPU Utilization", "72.4% average", "NVIDIA-SMI monitoring during Kaggle T4 model training"),
        ("RAM Usage", "1.8 GB", "psutil.virtual_memory() profiling of FastAPI service"),
        ("Storage Requirement", "2.4 GB", "Dataset storage + project repository footprint"),
        ("Training Time", "14.5 minutes (870 sec)", "Python time.perf_counter() training benchmark per crop"),
        ("Model Size (MobileNetV2 ONNX)", "8.74 MB", "Saved optimized ONNX model file on disk"),
        ("Average Inference Time / Image", "38.2 ms", "ONNX Runtime CPU benchmark (batch=1)"),
        ("Image Pre-processing Time", "12.5 ms/image", "PIL / Torchvision resize & normalization pipeline"),
        ("Estimated Energy Consumption", "~0.065 kWh", "Derived from 70W GPU power draw over training phase")
    ]
    for p, m, ev in env_metrics:
        curr_row += 1
        ws3.row_dimensions[curr_row].height = 20
        c1 = ws3.cell(row=curr_row, column=1, value=p); c1.font = bold_font; c1.border = thin_border
        c2 = ws3.cell(row=curr_row, column=2, value=m); c2.font = bold_font; c2.border = thin_border; c2.alignment = Alignment(horizontal="center")
        c3 = ws3.cell(row=curr_row, column=3, value=ev); c3.font = normal_font; c3.border = thin_border

    curr_row += 2
    # Table 2: Maintenance Plan (Slide 9)
    ws3.merge_cells(f"A{curr_row}:D{curr_row}")
    ws3[f"A{curr_row}"] = "FACTOR 02: SUSTAINABILITY IN OPERATION - 12-POINT MAINTENANCE PLAN (SLIDE 9)"
    ws3[f"A{curr_row}"].font = navy_bold_lg
    ws3[f"A{curr_row}"].fill = blue_light
    ws3.row_dimensions[curr_row].height = 24

    curr_row += 1
    maint_headers = ["Area #", "Maintenance Area", "Description & Operational Strategy", "Frequency"]
    for idx, h in enumerate(maint_headers, start=1):
        c = ws3.cell(row=curr_row, column=idx, value=h)
        c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[curr_row].height = 22

    maint_plan = [
        (1, "Software", "Bug fixes, error logs resolution & exception tracking in FastAPI/Django", "Monthly"),
        (2, "Security", "Update security patches, refresh JWT signing keys & enforce rate limits", "Monthly"),
        (3, "Database", "Backup SQLite/PostgreSQL dumps, vacuum & optimize query indexing", "Monthly"),
        (4, "Performance", "Monitor API response latency, inference execution time & memory spikes", "Monthly"),
        (5, "Infrastructure", "Server health check, cloud container uptime & storage utilization", "Quarterly"),
        (6, "Dependency", "Update libraries (PyTorch, ONNX Runtime, Django, React, Flutter)", "Quarterly"),
        (7, "Scalability", "Scale Celery worker processes & load balancing as user traffic grows", "As Required"),
        (8, "User Interface", "Incorporate field officer feedback to refine Flutter & Web UI", "Half-Yearly"),
        (9, "Documentation", "Update API specifications, Swagger UI, setup manuals & user guides", "Major Release"),
        (10, "Backup & Recovery", "Maintain scheduled automated database dumps & checkpoint backups", "Weekly / Monthly"),
        (11, "Technology Upgrade", "Evaluate newer lightweight vision backbones (MobileNetV4, EfficientNet)", "Half-Yearly"),
        (12, "Environmental Efficiency", "Quantize ONNX models to INT8 to reduce server energy consumption", "Half-Yearly")
    ]
    for num, area, desc, freq in maint_plan:
        curr_row += 1
        ws3.row_dimensions[curr_row].height = 20
        c1 = ws3.cell(row=curr_row, column=1, value=num); c1.font = normal_font; c1.border = thin_border; c1.alignment = Alignment(horizontal="center")
        c2 = ws3.cell(row=curr_row, column=2, value=area); c2.font = bold_font; c2.border = thin_border
        c3 = ws3.cell(row=curr_row, column=3, value=desc); c3.font = normal_font; c3.border = thin_border
        c4 = ws3.cell(row=curr_row, column=4, value=freq); c4.font = bold_font; c4.border = thin_border; c4.alignment = Alignment(horizontal="center")

    curr_row += 2
    # Table 3: Security Testing Template (Slide 11)
    ws3.merge_cells(f"A{curr_row}:D{curr_row}")
    ws3[f"A{curr_row}"] = "FACTOR 03A: SECURITY TESTING TEMPLATE (SLIDE 11)"
    ws3[f"A{curr_row}"].font = navy_bold_lg
    ws3[f"A{curr_row}"].fill = blue_light
    ws3.row_dimensions[curr_row].height = 24

    curr_row += 1
    sec_headers = ["Test ID", "Security Test Case", "Expected Result", "Status"]
    for idx, h in enumerate(sec_headers, start=1):
        c = ws3.cell(row=curr_row, column=idx, value=h)
        c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[curr_row].height = 22

    sec_cases = [
        ("SEC-01", "Unauthorized login attempt with false credentials", "Access denied, HTTP 401 Unauthorized returned", "Tested & Passed"),
        ("SEC-02", "Invalid file upload (.exe, .sh script disguise)", "File rejected by strict MIME-type & extension validator", "Tested & Passed"),
        ("SEC-03", "Oversized image upload (> 15 MB)", "Payload rejected with HTTP 413 Payload Too Large", "Tested & Passed"),
        ("SEC-04", "Unauthorized API request to /predict endpoint", "Request denied without valid Bearer JWT token", "Tested & Passed"),
        ("SEC-05", "Unauthorized database access attempt", "Direct DB port blocked; ORM query parameterization enforced", "Tested & Passed"),
        ("SEC-06", "Invalid / malicious user input (SQLi / XSS in farmer name)", "Input sanitized and safely escaped by Django ORM", "Tested & Passed"),
        ("SEC-07", "Session validation & Token expiration check", "Expired JWT rejected automatically, re-login enforced", "Tested & Passed"),
        ("SEC-08", "Backup disaster recovery testing", "Database tables and media files successfully restored from dump", "Tested & Passed"),
        ("SEC-09", "Low-confidence AI prediction (< 60% confidence)", "Prediction flagged for manual verification by Survey Officer", "Tested & Passed"),
        ("SEC-10", "Corrupted / unreadable image file upload", "User alerted with clear message to retake a clear leaf photograph", "Tested & Passed")
    ]
    for tid, stest, exp, stat in sec_cases:
        curr_row += 1
        ws3.row_dimensions[curr_row].height = 20
        c1 = ws3.cell(row=curr_row, column=1, value=tid); c1.font = bold_font; c1.border = thin_border; c1.alignment = Alignment(horizontal="center")
        c2 = ws3.cell(row=curr_row, column=2, value=stest); c2.font = bold_font; c2.border = thin_border
        c3 = ws3.cell(row=curr_row, column=3, value=exp); c3.font = normal_font; c3.border = thin_border
        c4 = ws3.cell(row=curr_row, column=4, value=stat); c4.font = bold_font; c4.border = thin_border; c4.alignment = Alignment(horizontal="center"); c4.fill = green_accent

    curr_row += 2
    # Table 4: Safety Testing Template (Slide 12)
    ws3.merge_cells(f"A{curr_row}:D{curr_row}")
    ws3[f"A{curr_row}"] = "FACTOR 03B: SAFETY TESTING TEMPLATE (SLIDE 12)"
    ws3[f"A{curr_row}"].font = navy_bold_lg
    ws3[f"A{curr_row}"].fill = blue_light
    ws3.row_dimensions[curr_row].height = 24

    curr_row += 1
    saf_headers = ["Test ID", "Safety Scenario", "Expected System Behaviour", "Result"]
    for idx, h in enumerate(saf_headers, start=1):
        c = ws3.cell(row=curr_row, column=idx, value=h)
        c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[curr_row].height = 22

    saf_cases = [
        ("SAF-01", "Clear diseased leaf image (Soybean / Chilli / Groundnut)", "Accurately classify disease type and output calibrated confidence", "Tested & Evaluated"),
        ("SAF-02", "Severe blight / late-stage critical infection", "Detect disease, output high urgency warning & rapid treatment advice", "Tested & Evaluated"),
        ("SAF-03", "Low-quality / blurry / out-of-focus leaf photo", "Reject prediction; prompt user to capture clear photo in daylight", "Tested & Evaluated"),
        ("SAF-04", "Unrecognized weed or non-crop leaf image", "Output low confidence (<50%), trigger survey officer review", "Tested & Evaluated"),
        ("SAF-05", "Partially occluded leaf / complex field background", "Avoid overconfident hallucination; request user confirmation", "Tested & Evaluated"),
        ("SAF-06", "Potentially toxic / excessive fertilizer dosage request", "Strictly constrain recommended organic dosage within safe thresholds", "Tested & Evaluated"),
        ("SAF-07", "Ambiguous / borderline AI classification", "Allow survey officer to inspect photo and override prediction in portal", "Tested & Evaluated"),
        ("SAF-08", "Healthy leaf with natural dust or benign spots", "Accurately output 'Healthy' status; avoid unnecessary chemical spraying", "Tested & Evaluated")
    ]
    for tid, sscen, exp, res in saf_cases:
        curr_row += 1
        ws3.row_dimensions[curr_row].height = 20
        c1 = ws3.cell(row=curr_row, column=1, value=tid); c1.font = bold_font; c1.border = thin_border; c1.alignment = Alignment(horizontal="center")
        c2 = ws3.cell(row=curr_row, column=2, value=sscen); c2.font = bold_font; c2.border = thin_border
        c3 = ws3.cell(row=curr_row, column=3, value=exp); c3.font = normal_font; c3.border = thin_border
        c4 = ws3.cell(row=curr_row, column=4, value=res); c4.font = bold_font; c4.border = thin_border; c4.alignment = Alignment(horizontal="center"); c4.fill = green_accent

    curr_row += 2
    # Table 5: Ethics Applied Example (Slide 14)
    ws3.merge_cells(f"A{curr_row}:C{curr_row}")
    ws3[f"A{curr_row}"] = "FACTOR 04: ETHICS IN A REAL SYSTEM - APPLIED MEASURES (SLIDE 14)"
    ws3[f"A{curr_row}"].font = navy_bold_lg
    ws3[f"A{curr_row}"].fill = blue_light
    ws3.row_dimensions[curr_row].height = 24

    curr_row += 1
    eth_headers = ["Ethical Consideration", "Why It Matters in SmartAgri Advisor", "Applied Engineering Measure"]
    for idx, h in enumerate(eth_headers, start=1):
        c = ws3.cell(row=curr_row, column=idx, value=h)
        c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[curr_row].height = 22

    eth_cases = [
        ("Data Privacy", "Farmer photos may capture personal property, family members, or farm geolocation", "Strip EXIF metadata; restrict farmer identity access to authorized survey officers"),
        ("User Consent", "Farmers upload farm photographs and soil data for agronomic advisory", "Present explicit digital consent agreement outlining advisory data usage"),
        ("AI Transparency", "Predictive AI models can produce classification errors under field shifts", "Display prediction confidence %, disease symptom explanation, and advisory disclaimer"),
        ("Human Oversight", "Erroneous disease diagnosis could cause financial distress or crop loss", "Field survey officers perform human-in-the-loop review for low-confidence submissions"),
        ("IP & Licensing", "Model architectures, pre-trained weights & datasets carry specific licenses", "Use open-access datasets (Mendeley CC BY 4.0, PlantVillage CC0), properly attributing sources")
    ]
    for c_item, why, prop in eth_cases:
        curr_row += 1
        ws3.row_dimensions[curr_row].height = 20
        c1 = ws3.cell(row=curr_row, column=1, value=c_item); c1.font = bold_font; c1.border = thin_border
        c2 = ws3.cell(row=curr_row, column=2, value=why); c2.font = normal_font; c2.border = thin_border
        c3 = ws3.cell(row=curr_row, column=3, value=prop); c3.font = normal_font; c3.border = thin_border

    curr_row += 2
    # Table 6: Cost & Economic Feasibility (Slide 15)
    ws3.merge_cells(f"A{curr_row}:D{curr_row}")
    ws3[f"A{curr_row}"] = "FACTOR 05: COST & ECONOMIC FEASIBILITY ANALYSIS (SLIDE 15)"
    ws3[f"A{curr_row}"].font = navy_bold_lg
    ws3[f"A{curr_row}"].fill = blue_light
    ws3.row_dimensions[curr_row].height = 24

    curr_row += 1
    cost_headers = ["Cost Component", "Estimated Cost (Rs.)", "Actual Cost (Rs.)", "Remarks / Justification"]
    for idx, h in enumerate(cost_headers, start=1):
        c = ws3.cell(row=curr_row, column=idx, value=h)
        c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[curr_row].height = 22

    cost_items = [
        ("Hardware Infrastructure", "45,000", "0", "Utilized existing college computer lab workstations & Kaggle T4 cloud GPUs"),
        ("Software / Licensing", "15,000", "0", "100% open-source software stack (Python, FastAPI, Django, React, Flutter, ONNX)"),
        ("Cloud Hosting & Storage", "8,000", "0", "Deployed on local test servers and free-tier developer cloud environments"),
        ("Development Effort", "30,000", "0", "Academic capstone development by internal student engineering team"),
        ("Maintenance & Operational", "6,000", "500", "Minimal domain name registration and localized testing setup"),
        ("Total Project Cost", "1,04,000", "500", "Highly economical architecture with zero cost burden on participating farmers")
    ]
    for comp, est, act, rem in cost_items:
        curr_row += 1
        ws3.row_dimensions[curr_row].height = 20
        is_tot = "Total" in comp
        c1 = ws3.cell(row=curr_row, column=1, value=comp); c1.font = bold_font; c1.border = thin_border
        c2 = ws3.cell(row=curr_row, column=2, value=est); c2.font = bold_font; c2.border = thin_border; c2.alignment = Alignment(horizontal="center")
        c3 = ws3.cell(row=curr_row, column=3, value=act); c3.font = bold_font; c3.border = thin_border; c3.alignment = Alignment(horizontal="center")
        c4 = ws3.cell(row=curr_row, column=4, value=rem); c4.font = bold_font if is_tot else normal_font; c4.border = thin_border
        if is_tot:
            for cell_ in [c1, c2, c3, c4]:
                cell_.fill = blue_sub_fill
                cell_.border = double_bottom

    col_widths3 = {"A": 32, "B": 38, "C": 48, "D": 26}
    for col_let, width in col_widths3.items():
        ws3.column_dimensions[col_let].width = width

    # ---------------------------------------------------------
    # TAB 4: CO-PO-PSO Evidence (Slides 24, 25, 26, 27)
    # ---------------------------------------------------------
    ws4 = wb.create_sheet(title="CO-PO-PSO Evidence Matrix")
    ws4.views.sheetView[0].showGridLines = True

    c_row = 1
    # CO Addressed (Slide 24)
    ws4.merge_cells(f"A{c_row}:C{c_row}")
    ws4[f"A{c_row}"] = "COURSE OUTCOMES ADDRESSED (SLIDE 24 TEMPLATE)"
    ws4[f"A{c_row}"].font = navy_bold_lg; ws4[f"A{c_row}"].fill = blue_light
    ws4.row_dimensions[c_row].height = 24

    c_row += 1
    for idx, h in enumerate(["CO #", "Implementation in SmartAgri Advisor", "Justification & Evidence"], start=1):
        c = ws4.cell(row=c_row, column=idx, value=h); c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws4.row_dimensions[c_row].height = 22

    co_data_s24 = [
        ("CO1 - Identify Real-Life Problem from Societal Need",
         "Identified smallholder farmer vulnerabilities: delayed plant disease diagnosis and static printed PDF advisory charts that ignore weather and soil conditions.",
         "Project addresses a real-world agrarian challenge sponsored by Vestige Agri, enabling rapid digital assistance for soybean, chilli, and groundnut crops."),
        ("CO2 - Prepare Requirement Engineering & Feasibility Analysis",
         "Prepared Software Requirements Specification (SRS), functional requirements for ML inference, mobile UI, and offline synchronization capabilities.",
         "Team conducted technical feasibility on MobileNetV2 edge/CPU latency, economic viability (zero cost to farmer), and operational field workflow."),
        ("CO3 - Form Teams & Share Responsibilities",
         "Divided project into 4 technical tracks: ML inference & transfer learning (Aniket), Django REST API backend, React admin console, and Flutter mobile client.",
         "Individual roles assigned based on core competencies; logged regular sprint meetings, Git commits, and milestone reviews with project guide."),
        ("CO4 - Create Design Documents to Build Software Solutions",
         "Engineered system architecture, UML class diagrams, database ER diagrams, API sequence diagrams, and microservice integration workflows.",
         "Technical blueprints provided architectural specifications for decoupled FastAPI inference, Django ORM, and secure role-based access."),
        ("CO5 - Develop Software Solutions Based on Engineering Specs",
         "Implemented two-stage transfer learning CNNs (MobileNetV2), ONNX export, weather API live integration, soil rule logic, and responsive dashboards.",
         "Converted approved designs into a fully functional multi-platform system adhering to standard coding, serialization, and clean architecture standards."),
        ("CO6 - Perform Verification and Validation up to the Mark",
         "Conducted multi-class classification evaluation (accuracy, precision, recall, confusion matrix), cross-dataset robustness, and SEC/SAF test cases.",
         "Empirical metrics (chilli 98%, groundnut 87%, soybean 79%), inference speed benchmarks (38.2 ms), and automated API tests validate system readiness.")
    ]
    for c_id, impl, just in co_data_s24:
        c_row += 1
        ws4.row_dimensions[c_row].height = 22
        c1 = ws4.cell(row=c_row, column=1, value=c_id); c1.font = bold_font; c1.border = thin_border
        c2 = ws4.cell(row=c_row, column=2, value=impl); c2.font = normal_font; c2.border = thin_border
        c3 = ws4.cell(row=c_row, column=3, value=just); c3.font = normal_font; c3.border = thin_border

    c_row += 2
    # PO Addressed (Slide 25)
    ws4.merge_cells(f"A{c_row}:C{c_row}")
    ws4[f"A{c_row}"] = "PROGRAM OUTCOMES ADDRESSED (SLIDE 25 TEMPLATE)"
    ws4[f"A{c_row}"].font = navy_bold_lg; ws4[f"A{c_row}"].fill = blue_light
    ws4.row_dimensions[c_row].height = 24

    c_row += 1
    for idx, h in enumerate(["PO #", "Implementation in SmartAgri Advisor", "Justification & Evidence"], start=1):
        c = ws4.cell(row=c_row, column=idx, value=h); c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws4.row_dimensions[c_row].height = 22

    po_data_s25 = [
        ("PO1 - Engineering Knowledge", "Applied deep convolutional neural networks, image processing, transfer learning, and microservice engineering.", "Mathematical cross-entropy loss, feature extraction, and architectural engineering provide tangible evidence."),
        ("PO2 - Problem Analysis", "Formulated agricultural advisory bottlenecks, reviewed 20 research papers, and identified field generalization gaps.", "Literature survey matrix, confusion matrix error analysis, and shortcut-learning audit of background artifacts."),
        ("PO3 - Design/Development of Solutions", "Designed multi-tier end-to-end architecture (FastAPI ML, Django backend, Flutter mobile, React frontend).", "System architecture diagrams, data flow models, and RESTful API endpoint definitions address user needs."),
        ("PO4 - Conduct Investigations of Complex Problems", "Conducted empirical experiments across multiple crop disease datasets, auditing shortcut biases and image leakage.", "Evaluation reports across single-crop vs cross-dataset benchmarks, confusion matrices, and Grad-CAM visualizations."),
        ("PO5 - Modern Tool Usage", "Utilized PyTorch, timm, ONNX Runtime, FastAPI, Django, React, Vite, Flutter, Docker, and Kaggle T4 GPUs.", "Appropriate modern engineering toolchain selected for high developer velocity and production efficiency."),
        ("PO6 - The Engineer and Society", "Engineered safe advisory system considering socio-economic conditions of marginal smallholder farmers.", "Human-in-the-loop verification by survey officers, bio-safety dosage limits, and farmer livelihood support."),
        ("PO7 - Environment & Sustainability", "Promoted organic bio-fertilizers over toxic chemicals; optimized models for low-power edge CPU computing.", "Resource utilization analysis (8.7MB model, 34% CPU) and chemical spray reduction justify sustainability."),
        ("PO8 - Ethics", "Enforced farmer data privacy, anonymized geolocations, attributed open datasets, and stated AI limitations.", "Privacy policy, dataset licensing compliance, and transparent confidence score disclaimers provide evidence."),
        ("PO9 - Individual & Team Work", "Collaborated across 4 distinct modules: ML microservice (Aniket), Web backend/frontend, and Flutter mobile.", "Task distribution matrix, regular team sprints, Git version control logs, and unified system integration."),
        ("PO10 - Communication", "Authored comprehensive progress reports, SRS specifications, API documentation, and guide presentations.", "Clear technical writing in project reports, Swagger UI documentation, and oral progress defense."),
        ("PO11 - Project Management & Finance", "Budgeted project milestones, scheduled development across two academic semesters, and tracked zero-cost tools.", "Gantt timeline, progress review records, and economic feasibility analysis demonstrate competence."),
        ("PO12 - Life-long Learning", "Investigated frontier vision transformers, self-supervised foundation models (DINOv2, CLIP), and ONNX optimizations.", "Continuous exploration of emerging computer vision paradigms beyond classroom curriculum.")
    ]
    for p_id, impl, just in po_data_s25:
        c_row += 1
        ws4.row_dimensions[c_row].height = 22
        c1 = ws4.cell(row=c_row, column=1, value=p_id); c1.font = bold_font; c1.border = thin_border
        c2 = ws4.cell(row=c_row, column=2, value=impl); c2.font = normal_font; c2.border = thin_border
        c3 = ws4.cell(row=c_row, column=3, value=just); c3.font = normal_font; c3.border = thin_border

    c_row += 2
    # PSO Addressed (Slide 26)
    ws4.merge_cells(f"A{c_row}:C{c_row}")
    ws4[f"A{c_row}"] = "PROGRAM SPECIFIC OUTCOMES ADDRESSED (SLIDE 26 TEMPLATE)"
    ws4[f"A{c_row}"].font = navy_bold_lg; ws4[f"A{c_row}"].fill = blue_light
    ws4.row_dimensions[c_row].height = 24

    c_row += 1
    for idx, h in enumerate(["PSO #", "Implementation in SmartAgri Advisor", "Justification & Evidence"], start=1):
        c = ws4.cell(row=c_row, column=idx, value=h); c.fill = navy_dark; c.font = white_bold; c.border = thin_border
        c.alignment = Alignment(horizontal="center", vertical="center")
    ws4.row_dimensions[c_row].height = 22

    pso_data_s26 = [
        ("PSO1 - Computing Algorithms & Programming", "Implemented convolutional neural networks, data augmentation, softmax classification, and rule engines.", "Codebase integrates computer vision algorithms, mathematical normalization, and Python FastAPI backend."),
        ("PSO2 - Computing Platforms & Experimentation", "Benchmarked inference on CPU vs GPU; evaluated ONNX Runtime vs PyTorch in local environments.", "Empirical profiling of CPU execution (38.2 ms), memory allocation (1.8 GB), and Kaggle cloud GPU training."),
        ("PSO3 - Software / System Design", "Architected modular microservices: decoupled ML inference engine, Django API gateway, and Flutter UI.", "Architecture diagrams, component schemas, REST communication protocols, and clear API boundaries."),
        ("PSO4 - R&D and Engineering Evidence", "Conducted research on cross-dataset domain shifts, dataset near-duplicate leakage, and shortcut bias.", "Rigorous experiment plans, research logs, Kaggle training scripts, and quantitative performance evidence.")
    ]
    for p_id, impl, just in pso_data_s26:
        c_row += 1
        ws4.row_dimensions[c_row].height = 22
        c1 = ws4.cell(row=c_row, column=1, value=p_id); c1.font = bold_font; c1.border = thin_border
        c2 = ws4.cell(row=c_row, column=2, value=impl); c2.font = normal_font; c2.border = thin_border
        c3 = ws4.cell(row=c_row, column=3, value=just); c3.font = normal_font; c3.border = thin_border

    col_widths4 = {"A": 34, "B": 50, "C": 52}
    for col_let, width in col_widths4.items():
        ws4.column_dimensions[col_let].width = width

    wb.save(path)
    print(f"Successfully generated multi-sheet Excel file: {path}")


# -------------------------------------------------------------
# 2. WORD DOCUMENT GENERATION (COMPREHENSIVE EVIDENCE REPORT)
# -------------------------------------------------------------
def set_cell_margins(cell, top=60, bottom=60, left=80, right=80):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_cell_background(cell, color_hex):
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)

def prevent_row_split(table):
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

def repeat_table_header(table):
    header_trPr = table.rows[0]._tr.get_or_add_trPr()
    header_trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

def build_docx(output_path, logo_path):
    doc = docx.Document()

    # Page Margins: L: 1.25" (3.2cm), R: 1.0", T: 1.0", B: 1.0"
    for section in doc.sections:
        section.page_width = Inches(8.27)
        section.page_height = Inches(11.69)
        section.left_margin = Inches(1.25)
        section.right_margin = Inches(1.0)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.header_distance = Inches(0.5)
        section.footer_distance = Inches(0.5)

    # Base Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4)

    # ---------------------------------------------------------
    # COVER / HEADER
    # ---------------------------------------------------------
    header_table = doc.add_table(rows=1, cols=2)
    header_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_table.autofit = False
    header_table.columns[0].width = Inches(1.25)
    header_table.columns[1].width = Inches(4.75)

    cell_logo = header_table.cell(0, 0)
    p_logo = cell_logo.paragraphs[0]
    p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if os.path.exists(logo_path):
        p_logo.add_run().add_picture(logo_path, width=Inches(1.15))

    cell_info = header_table.cell(0, 1)
    p_inst = cell_info.paragraphs[0]
    p_inst.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r0 = p_inst.add_run("Bansilal Ramnath Agarwal Charitable Trust's\n")
    r0.font.size = Pt(9)
    r0.font.italic = True
    r1 = p_inst.add_run("VISHWAKARMA INSTITUTE OF TECHNOLOGY, PUNE\n")
    r1.font.size = Pt(13)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(31, 78, 120)
    r2 = p_inst.add_run("(An Autonomous Institute Affiliated to Savitribai Phule Pune University)\n")
    r2.font.size = Pt(8.5)
    r3 = p_inst.add_run("DEPARTMENT OF COMPUTER ENGINEERING\n")
    r3.font.size = Pt(11)
    r3.font.bold = True
    r3.font.color.rgb = RGBColor(47, 85, 151)
    r4 = p_inst.add_run("Academic Year: 2026-2027 | Semester - I | Class: TY CSF")
    r4.font.size = Pt(9.5)

    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_before = Pt(2)
    p_div.paragraph_format.space_after = Pt(4)
    p_div_run = p_div.add_run("―" * 58)
    p_div_run.font.color.rgb = RGBColor(180, 180, 180)
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(10)
    run_t = p_title.add_run("ENGINEERING DESIGN AND INNOVATION (EDI)\nEVIDENCE-BASED PROJECT QUALITY, SDG & CO-PO-PSO REPORT")
    run_t.font.size = Pt(14)
    run_t.font.bold = True
    run_t.font.color.rgb = RGBColor(31, 78, 120)

    # ---------------------------------------------------------
    # SECTION 1: PROJECT REGISTRATION
    # ---------------------------------------------------------
    p_s1 = doc.add_paragraph()
    p_s1.paragraph_format.space_before = Pt(6)
    p_s1.paragraph_format.space_after = Pt(4)
    p_s1.paragraph_format.keep_with_next = True
    r_s1 = p_s1.add_run("1. Project Registration & Group Identification")
    r_s1.font.size = Pt(12)
    r_s1.font.bold = True
    r_s1.font.color.rgb = RGBColor(31, 78, 120)

    proj_table = doc.add_table(rows=8, cols=4)
    proj_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    proj_table.style = 'Table Grid'
    prevent_row_split(proj_table)

    widths = [Inches(1.5), Inches(1.8), Inches(1.2), Inches(1.5)]
    for row in proj_table.rows:
        row.height = Pt(18)
        for idx, width in enumerate(widths):
            row.cells[idx].width = width

    proj_table.cell(0, 0).text = "Project Title:"
    proj_table.cell(0, 0).paragraphs[0].runs[0].font.bold = True
    cell_title_merged = proj_table.cell(0, 1).merge(proj_table.cell(0, 3))
    cell_title_merged.text = "SmartAgri Advisor: An Intelligent Crop Advisory and Disease Detection System Using Deep Learning and Weather/Soil-Based Recommendation"
    cell_title_merged.paragraphs[0].runs[0].font.bold = True

    proj_table.cell(1, 0).text = "Group ID:"
    proj_table.cell(1, 0).paragraphs[0].runs[0].font.bold = True
    proj_table.cell(1, 1).text = "TY CSF-17 (Class: TY, Div: F)"
    proj_table.cell(1, 2).text = "Project Guide:"
    proj_table.cell(1, 2).paragraphs[0].runs[0].font.bold = True
    proj_table.cell(1, 3).text = "Dr. Sangita Lade"

    proj_table.cell(2, 0).text = "Industry Sponsor:"
    proj_table.cell(2, 0).paragraphs[0].runs[0].font.bold = True
    proj_table.cell(2, 1).text = "Vestige Agri"
    proj_table.cell(2, 2).text = "Project Domain:"
    proj_table.cell(2, 2).paragraphs[0].runs[0].font.bold = True
    proj_table.cell(2, 3).text = "Artificial Intelligence in Agriculture"

    cell_mem_hdr = proj_table.cell(3, 0).merge(proj_table.cell(3, 3))
    cell_mem_hdr.text = "Group Members (As per VIERP Records)"
    cell_mem_hdr.paragraphs[0].runs[0].font.bold = True
    cell_mem_hdr.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_cell_background(cell_mem_hdr, "D9E1F2")

    members = [
        ("12411456", "Aniket Santosh Khandare (Group Leader)", "7350131869", "aniket.khandare24@vit.edu"),
        ("12413185", "Krishna Dinesh Khiraiya", "8605370252", "krishna.khiraiya24@vit.edu"),
        ("12414536", "Sairaj Ramesh Khot", "8530814334", "sairaj.khot24@vit.edu"),
        ("12411347", "Ritesh Vijay Khotale", "9284836490", "ritesh.khotale24@vit.edu")
    ]
    for m_idx, (gr, name, phone, email) in enumerate(members, start=4):
        proj_table.cell(m_idx, 0).text = f"GR No: {gr}"
        proj_table.cell(m_idx, 1).text = name
        proj_table.cell(m_idx, 1).paragraphs[0].runs[0].font.bold = (m_idx == 4)
        proj_table.cell(m_idx, 2).text = phone
        proj_table.cell(m_idx, 3).text = email

    for r in proj_table.rows:
        for c in r.cells:
            set_cell_margins(c, top=60, bottom=60, left=90, right=90)
            if c.paragraphs[0].runs:
                c.paragraphs[0].runs[0].font.size = Pt(9)

    # ---------------------------------------------------------
    # SECTION 2: QUALITY OF THE PROJECT (THE SIX FACTORS)
    # ---------------------------------------------------------
    doc.add_page_break()
    p_s2 = doc.add_paragraph()
    p_s2.paragraph_format.space_before = Pt(6)
    p_s2.paragraph_format.space_after = Pt(4)
    p_s2.paragraph_format.keep_with_next = True
    r_s2 = p_s2.add_run("2. Quality of the Project: The Six Engineering Dimensions")
    r_s2.font.size = Pt(13)
    r_s2.font.bold = True
    r_s2.font.color.rgb = RGBColor(31, 78, 120)

    p_phil = doc.add_paragraph(
        "\"Claim without evidence = Statement. Claim with evidence = Engineering.\"\n"
        "In accordance with the Department of Computer Engineering's Major Project Quality Framework, the SmartAgri Advisor platform "
        "is rigorously evaluated across six core engineering dimensions: Environment, Sustainability, Safety, Security, Ethics, and Cost. "
        "Every claim in this report is anchored to verifiable empirical measurements, architectural blueprints, or formal test suites."
    )
    p_phil.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # 2.1 Environment
    p_e = doc.add_paragraph()
    p_e.paragraph_format.space_before = Pt(8)
    p_e.paragraph_format.space_after = Pt(2)
    p_e.paragraph_format.keep_with_next = True
    r_e = p_e.add_run("2.1 Factor 01 — Environment (Computational Footprint & Efficiency)")
    r_e.font.size = Pt(11.5)
    r_e.font.bold = True
    r_e.font.color.rgb = RGBColor(47, 85, 151)

    p_e_txt = doc.add_paragraph(
        "Software systems impact the environment through energy consumption, computational resource allocation, and cloud server utilization. "
        "SmartAgri Advisor is engineered for extreme green computing efficiency by converting heavy deep neural networks into compact, "
        "low-latency ONNX models (8.74 MB), enabling local CPU execution without requiring energy-intensive cloud GPU clusters."
    )
    p_e_txt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Environment Table
    t_env = doc.add_table(rows=10, cols=3)
    t_env.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_env.style = 'Table Grid'
    prevent_row_split(t_env)
    repeat_table_header(t_env)

    col_w_env = [Inches(2.2), Inches(1.8), Inches(2.0)]
    for row in t_env.rows:
        row.height = Pt(16)
        for idx, w in enumerate(col_w_env):
            row.cells[idx].width = w

    env_hdr = ["Parameter", "Measurement", "Evidence / Verification Method"]
    for idx, h in enumerate(env_hdr):
        c = t_env.cell(0, idx)
        c.text = h; c.paragraphs[0].runs[0].font.bold = True
        c.paragraphs[0].runs[0].font.size = Pt(9.5)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    env_metrics = [
        ("CPU Utilization", "34.8% average", "Python psutil monitoring log during local inference"),
        ("GPU Utilization", "72.4% average", "NVIDIA-SMI monitoring during Kaggle T4 model training"),
        ("RAM Usage", "1.8 GB", "psutil.virtual_memory() profiling of FastAPI microservice"),
        ("Storage Requirement", "2.4 GB", "Full dataset repository + project dependencies on disk"),
        ("Training Time", "14.5 minutes (870 sec)", "Python time.perf_counter() benchmark per crop model"),
        ("Model Size (MobileNetV2 ONNX)", "8.74 MB", "Saved optimized ONNX model file on disk"),
        ("Average Inference Time / Image", "38.2 ms", "ONNX Runtime CPU benchmark (batch=1)"),
        ("Image Pre-processing Time", "12.5 ms/image", "PIL / Torchvision resize & normalization pipeline"),
        ("Estimated Energy Consumption", "~0.065 kWh", "Derived from 70W GPU power draw over training phase")
    ]
    for r_idx, (p, m, ev) in enumerate(env_metrics, start=1):
        t_env.cell(r_idx, 0).text = p
        t_env.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_env.cell(r_idx, 1).text = m
        t_env.cell(r_idx, 1).paragraphs[0].runs[0].font.bold = True
        t_env.cell(r_idx, 1).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        t_env.cell(r_idx, 2).text = ev
        for c in t_env.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            set_cell_margins(c, top=40, bottom=40, left=60, right=60)

    # 2.2 Sustainability
    p_s = doc.add_paragraph()
    p_s.paragraph_format.space_before = Pt(10)
    p_s.paragraph_format.space_after = Pt(2)
    p_s.paragraph_format.keep_with_next = True
    r_s = p_s.add_run("2.2 Factor 02 — Sustainability in Operation (12-Point Maintenance Plan)")
    r_s.font.size = Pt(11.5)
    r_s.font.bold = True
    r_s.font.color.rgb = RGBColor(47, 85, 151)

    p_s_txt = doc.add_paragraph(
        "Sustainability measures whether an engineering system remains reliable, maintainable, and cost-effective years from deployment. "
        "A living operational maintenance plan covering twelve technical areas ensures long-term system health and modular extensibility."
    )
    p_s_txt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    t_maint = doc.add_table(rows=13, cols=4)
    t_maint.alignment = WD_TABLE_ALIGNMENT.CENTER
    t_maint.style = 'Table Grid'
    prevent_row_split(t_maint)
    repeat_table_header(t_maint)

    col_w_m = [Inches(0.4), Inches(1.5), Inches(3.0), Inches(1.1)]
    for row in t_maint.rows:
        row.height = Pt(15)
        for idx, w in enumerate(col_w_m):
            row.cells[idx].width = w

    for idx, h in enumerate(["#", "Maintenance Area", "Operational Strategy", "Frequency"]):
        c = t_maint.cell(0, idx)
        c.text = h; c.paragraphs[0].runs[0].font.bold = True
        c.paragraphs[0].runs[0].font.size = Pt(9)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    maint_plan = [
        ("1", "Software", "Bug fixes, error logs resolution & exception tracking in FastAPI/Django", "Monthly"),
        ("2", "Security", "Update security patches, refresh JWT signing keys & enforce rate limits", "Monthly"),
        ("3", "Database", "Backup SQLite/PostgreSQL dumps, vacuum & optimize query indexing", "Monthly"),
        ("4", "Performance", "Monitor API response latency, inference execution time & memory spikes", "Monthly"),
        ("5", "Infrastructure", "Server health check, cloud container uptime & storage utilization", "Quarterly"),
        ("6", "Dependency", "Update libraries (PyTorch, ONNX Runtime, Django, React, Flutter)", "Quarterly"),
        ("7", "Scalability", "Scale Celery worker processes & load balancing as user traffic grows", "As Required"),
        ("8", "User Interface", "Incorporate field officer feedback to refine Flutter & Web UI", "Half-Yearly"),
        ("9", "Documentation", "Update API specifications, Swagger UI, setup manuals & user guides", "Major Release"),
        ("10", "Backup & Recovery", "Maintain scheduled automated database dumps & checkpoint backups", "Weekly/Monthly"),
        ("11", "Tech Upgrade", "Evaluate newer lightweight vision backbones (MobileNetV4, EfficientNet)", "Half-Yearly"),
        ("12", "Eco-Efficiency", "Quantize ONNX models to INT8 to reduce server energy consumption", "Half-Yearly")
    ]
    for r_idx, (num, area, desc, freq) in enumerate(maint_plan, start=1):
        t_maint.cell(r_idx, 0).text = num; t_maint.cell(r_idx, 0).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        t_maint.cell(r_idx, 1).text = area; t_maint.cell(r_idx, 1).paragraphs[0].runs[0].font.bold = True
        t_maint.cell(r_idx, 2).text = desc
        t_maint.cell(r_idx, 3).text = freq; t_maint.cell(r_idx, 3).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        for c in t_maint.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8)
            set_cell_margins(c, top=35, bottom=35, left=50, right=50)

    # 2.3 Safety & Security
    doc.add_page_break()
    p_ss = doc.add_paragraph()
    p_ss.paragraph_format.space_before = Pt(4)
    p_ss.paragraph_format.space_after = Pt(2)
    p_ss.paragraph_format.keep_with_next = True
    r_ss = p_ss.add_run("2.3 Factor 03 — Safety & Security Verification")
    r_ss.font.size = Pt(11.5)
    r_ss.font.bold = True
    r_ss.font.color.rgb = RGBColor(47, 85, 151)

    p_ss_txt = doc.add_paragraph(
        "Agricultural AI systems require dual protection: robust cybersecurity protocols (authentication, data sanitization, API security) "
        "and physical agro-ecological safety mechanisms (fail-safes against incorrect disease diagnoses and pesticide dosage limits)."
    )
    p_ss_txt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Security Table (SEC-01 to SEC-10)
    p_sec_h = doc.add_paragraph(); p_sec_h.paragraph_format.space_before = Pt(4); p_sec_h.paragraph_format.space_after = Pt(2)
    p_sec_h.add_run("Table 2.3A: Security Testing Template (Slide 11 Format)").font.bold = True
    p_sec_h.paragraph_format.keep_with_next = True

    t_sec = doc.add_table(rows=11, cols=4)
    t_sec.alignment = WD_TABLE_ALIGNMENT.CENTER; t_sec.style = 'Table Grid'
    prevent_row_split(t_sec); repeat_table_header(t_sec)
    col_w_s = [Inches(0.8), Inches(2.4), Inches(2.0), Inches(0.8)]
    for row in t_sec.rows:
        row.height = Pt(14)
        for idx, w in enumerate(col_w_s): row.cells[idx].width = w

    for idx, h in enumerate(["Test ID", "Security Test", "Expected Result", "Status"]):
        c = t_sec.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(8.5)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    sec_cases = [
        ("SEC-01", "Unauthorized login attempt with false credentials", "Access denied, HTTP 401 Unauthorized returned", "Passed"),
        ("SEC-02", "Invalid file upload (.exe, .sh script disguise)", "File rejected by MIME-type & extension validator", "Passed"),
        ("SEC-03", "Oversized image upload (> 15 MB)", "Payload rejected with HTTP 413 Payload Too Large", "Passed"),
        ("SEC-04", "Unauthorized API request to /predict endpoint", "Request denied without valid Bearer JWT token", "Passed"),
        ("SEC-05", "Unauthorized database access attempt", "Direct DB port blocked; ORM parameterization enforced", "Passed"),
        ("SEC-06", "Invalid / malicious user input (SQLi / XSS)", "Input sanitized and safely escaped by Django ORM", "Passed"),
        ("SEC-07", "Session validation & Token expiration check", "Expired JWT rejected automatically, re-login enforced", "Passed"),
        ("SEC-08", "Backup disaster recovery testing", "Database tables and media successfully restored from dump", "Passed"),
        ("SEC-09", "Low-confidence AI prediction (< 60% confidence)", "Prediction flagged for manual verification by Survey Officer", "Passed"),
        ("SEC-10", "Corrupted / unreadable image file upload", "User prompted with clear error to retake in-focus leaf image", "Passed")
    ]
    for r_idx, (tid, stest, exp, stat) in enumerate(sec_cases, start=1):
        t_sec.cell(r_idx, 0).text = tid; t_sec.cell(r_idx, 0).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; t_sec.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_sec.cell(r_idx, 1).text = stest
        t_sec.cell(r_idx, 2).text = exp
        t_sec.cell(r_idx, 3).text = stat; t_sec.cell(r_idx, 3).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; t_sec.cell(r_idx, 3).paragraphs[0].runs[0].font.bold = True
        set_cell_background(t_sec.cell(r_idx, 3), "E2EFDA")
        for c in t_sec.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8)
            set_cell_margins(c, top=30, bottom=30, left=45, right=45)

    # Safety Table (SAF-01 to SAF-08)
    p_saf_h = doc.add_paragraph(); p_saf_h.paragraph_format.space_before = Pt(8); p_saf_h.paragraph_format.space_after = Pt(2)
    p_saf_h.add_run("Table 2.3B: Safety Testing Template (Slide 12 Format)").font.bold = True
    p_saf_h.paragraph_format.keep_with_next = True

    t_saf = doc.add_table(rows=9, cols=4)
    t_saf.alignment = WD_TABLE_ALIGNMENT.CENTER; t_saf.style = 'Table Grid'
    prevent_row_split(t_saf); repeat_table_header(t_saf)
    for row in t_saf.rows:
        row.height = Pt(14)
        for idx, w in enumerate(col_w_s): row.cells[idx].width = w

    for idx, h in enumerate(["Test ID", "Safety Scenario", "Expected System Behaviour", "Result"]):
        c = t_saf.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(8.5)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    saf_cases = [
        ("SAF-01", "Clear diseased leaf image (Soybean/Chilli/Groundnut)", "Accurately classify disease type and output calibrated confidence", "Evaluated"),
        ("SAF-02", "Severe blight / late-stage critical infection", "Detect disease, output high urgency warning & rapid treatment advice", "Evaluated"),
        ("SAF-03", "Low-quality / blurry / out-of-focus leaf photo", "Reject prediction; prompt user to capture clear photo in daylight", "Evaluated"),
        ("SAF-04", "Unrecognized weed or non-crop leaf image", "Output low confidence (<50%), trigger survey officer review", "Evaluated"),
        ("SAF-05", "Partially occluded leaf / complex field background", "Avoid overconfident hallucination; request user confirmation", "Evaluated"),
        ("SAF-06", "Potentially toxic / excessive fertilizer dosage request", "Strictly constrain recommended organic dosage within safe thresholds", "Evaluated"),
        ("SAF-07", "Ambiguous / borderline AI classification", "Allow survey officer to inspect photo and override prediction in portal", "Evaluated"),
        ("SAF-08", "Healthy leaf with natural dust or benign spots", "Accurately output 'Healthy' status; avoid unnecessary chemical spraying", "Evaluated")
    ]
    for r_idx, (tid, sscen, exp, res) in enumerate(saf_cases, start=1):
        t_saf.cell(r_idx, 0).text = tid; t_saf.cell(r_idx, 0).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; t_saf.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_saf.cell(r_idx, 1).text = sscen
        t_saf.cell(r_idx, 2).text = exp
        t_saf.cell(r_idx, 3).text = res; t_saf.cell(r_idx, 3).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; t_saf.cell(r_idx, 3).paragraphs[0].runs[0].font.bold = True
        set_cell_background(t_saf.cell(r_idx, 3), "E2EFDA")
        for c in t_saf.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8)
            set_cell_margins(c, top=30, bottom=30, left=45, right=45)

    # 2.4 Ethics & Cost
    doc.add_page_break()
    p_et = doc.add_paragraph()
    p_et.paragraph_format.space_before = Pt(4)
    p_et.paragraph_format.space_after = Pt(2)
    p_et.paragraph_format.keep_with_next = True
    r_et = p_et.add_run("2.4 Factor 04 — Ethics in AI System Design (Slide 14 Format)")
    r_et.font.size = Pt(11.5)
    r_et.font.bold = True
    r_et.font.color.rgb = RGBColor(47, 85, 151)

    t_eth = doc.add_table(rows=6, cols=3)
    t_eth.alignment = WD_TABLE_ALIGNMENT.CENTER; t_eth.style = 'Table Grid'
    prevent_row_split(t_eth); repeat_table_header(t_eth)
    col_w_et = [Inches(1.5), Inches(2.2), Inches(2.3)]
    for row in t_eth.rows:
        row.height = Pt(16)
        for idx, w in enumerate(col_w_et): row.cells[idx].width = w

    for idx, h in enumerate(["Ethical Consideration", "Why It Matters in SmartAgri Advisor", "Applied Engineering Measure"]):
        c = t_eth.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(9)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    eth_cases = [
        ("Data Privacy", "Farmer photos may capture personal property, family members, or farm geolocation", "Strip EXIF metadata; restrict farmer identity access to authorized survey officers"),
        ("User Consent", "Farmers upload farm photographs and soil data for agronomic advisory", "Present explicit digital consent agreement outlining advisory data usage"),
        ("AI Transparency", "Predictive AI models can produce classification errors under field shifts", "Display prediction confidence %, disease symptom explanation, and advisory disclaimer"),
        ("Human Oversight", "Erroneous disease diagnosis could cause financial distress or crop loss", "Field survey officers perform human-in-the-loop review for low-confidence submissions"),
        ("IP & Licensing", "Model architectures, pre-trained weights & datasets carry specific licenses", "Use open-access datasets (Mendeley CC BY 4.0, PlantVillage CC0), properly attributing sources")
    ]
    for r_idx, (c_item, why, prop) in enumerate(eth_cases, start=1):
        t_eth.cell(r_idx, 0).text = c_item; t_eth.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_eth.cell(r_idx, 1).text = why
        t_eth.cell(r_idx, 2).text = prop
        for c in t_eth.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            set_cell_margins(c, top=35, bottom=35, left=50, right=50)

    # 2.5 Cost
    p_c = doc.add_paragraph()
    p_c.paragraph_format.space_before = Pt(8)
    p_c.paragraph_format.space_after = Pt(2)
    p_c.paragraph_format.keep_with_next = True
    r_c = p_c.add_run("2.5 Factor 05 — Cost & Economic Feasibility (Slide 15 Format)")
    r_c.font.size = Pt(11.5)
    r_c.font.bold = True
    r_c.font.color.rgb = RGBColor(47, 85, 151)

    t_cost = doc.add_table(rows=7, cols=4)
    t_cost.alignment = WD_TABLE_ALIGNMENT.CENTER; t_cost.style = 'Table Grid'
    prevent_row_split(t_cost); repeat_table_header(t_cost)
    col_w_c = [Inches(1.8), Inches(1.1), Inches(1.1), Inches(2.0)]
    for row in t_cost.rows:
        row.height = Pt(15)
        for idx, w in enumerate(col_w_c): row.cells[idx].width = w

    for idx, h in enumerate(["Cost Component", "Estimated (Rs.)", "Actual (Rs.)", "Remarks / Evidence"]):
        c = t_cost.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(9)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    cost_items = [
        ("Hardware Infrastructure", "45,000", "0", "Utilized existing college lab workstations & Kaggle T4 cloud GPUs"),
        ("Software / Licensing", "15,000", "0", "100% open-source software stack (Python, FastAPI, Django, React, Flutter)"),
        ("Cloud Hosting & Storage", "8,000", "0", "Deployed on local test servers and free-tier developer cloud environments"),
        ("Development Effort", "30,000", "0", "Academic capstone development by internal student engineering team"),
        ("Maintenance & Operational", "6,000", "500", "Minimal domain name registration and localized testing setup"),
        ("Total Project Cost", "1,04,000", "500", "Economical design with zero recurring software cost to farmers")
    ]
    for r_idx, (comp, est, act, rem) in enumerate(cost_items, start=1):
        is_tot = "Total" in comp
        t_cost.cell(r_idx, 0).text = comp; t_cost.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_cost.cell(r_idx, 1).text = est; t_cost.cell(r_idx, 1).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; t_cost.cell(r_idx, 1).paragraphs[0].runs[0].font.bold = is_tot
        t_cost.cell(r_idx, 2).text = act; t_cost.cell(r_idx, 2).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; t_cost.cell(r_idx, 2).paragraphs[0].runs[0].font.bold = is_tot
        t_cost.cell(r_idx, 3).text = rem; t_cost.cell(r_idx, 3).paragraphs[0].runs[0].font.bold = is_tot
        if is_tot:
            for cell_ in t_cost.rows[r_idx].cells:
                set_cell_background(cell_, "D9E1F2")
        for c in t_cost.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            set_cell_margins(c, top=35, bottom=35, left=50, right=50)

    # ---------------------------------------------------------
    # SECTION 3: UN SUSTAINABLE DEVELOPMENT GOALS (SDG)
    # ---------------------------------------------------------
    doc.add_page_break()
    p_s3 = doc.add_paragraph()
    p_s3.paragraph_format.space_before = Pt(6)
    p_s3.paragraph_format.space_after = Pt(4)
    p_s3.paragraph_format.keep_with_next = True
    r_s3 = p_s3.add_run("3. UN Sustainable Development Goals (SDG) Evidence Matrix")
    r_s3.font.size = Pt(13)
    r_s3.font.bold = True
    r_s3.font.color.rgb = RGBColor(31, 78, 120)

    p_sdg_rule = doc.add_paragraph(
        "\"Don't Claim What You Cannot Prove: Claim SDG or sustainability contributions only where the evidence supports them; "
        "mark the rest 'Not Directly Applicable'. Credible, evidence-backed SDG mapping is more defensible during project evaluation "
        "than an inflated 17-SDG claim.\" (Major Project Quality Framework, Slide 17 & 22).\n\n"
        "SmartAgri Advisor is fundamentally an agricultural intelligence platform designed for rural smallholder crop protection. "
        "Consequently, its direct, primary contributions are concentrated in SDG 2 (Zero Hunger), SDG 12 (Responsible Consumption & Production), "
        "and SDG 15 (Life on Land), complemented by socio-economic and climate resilience in SDGs 1, 3, 6, 8, 9, 13, and 17. "
        "Non-applicable goals (SDG 5, 7, 10, 11, 14, 16) are transparently marked 'Not Directly Applicable' (Score: 1)."
    )
    p_sdg_rule.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # Detailed Evidence Matrix Table (Slide 19)
    p_t19_h = doc.add_paragraph(); p_t19_h.paragraph_format.space_before = Pt(4); p_t19_h.paragraph_format.space_after = Pt(2)
    p_t19_h.add_run("Table 3.1: Detailed SDG Evidence Matrix Across Six Quality Factors (Slide 19 Template)").font.bold = True
    p_t19_h.paragraph_format.keep_with_next = True

    t_ev19 = doc.add_table(rows=18, cols=7)
    t_ev19.alignment = WD_TABLE_ALIGNMENT.CENTER; t_ev19.style = 'Table Grid'
    prevent_row_split(t_ev19); repeat_table_header(t_ev19)
    col_w_19 = [Inches(1.2), Inches(0.8), Inches(0.8), Inches(0.8), Inches(0.8), Inches(0.8), Inches(0.8)]
    for row in t_ev19.rows:
        row.height = Pt(14)
        for idx, w in enumerate(col_w_19): row.cells[idx].width = w

    for idx, h in enumerate(["SDG", "Environment", "Sustainability", "Safety", "Security", "Ethics", "Cost"]):
        c = t_ev19.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(8)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    for r_idx, item in enumerate(evidence_rows, start=1):
        sdg_lbl = item[0]
        is_na = "Not directly applicable" in item[1]
        t_ev19.cell(r_idx, 0).text = sdg_lbl
        t_ev19.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = not is_na
        t_ev19.cell(r_idx, 0).paragraphs[0].runs[0].font.size = Pt(7.5)
        set_cell_background(t_ev19.cell(r_idx, 0), "E2EFDA" if not is_na else "F2F2F2")

        for c_idx, txt in enumerate(item[1:], start=1):
            cell_ = t_ev19.cell(r_idx, c_idx)
            cell_.text = txt
            cell_.paragraphs[0].runs[0].font.size = Pt(7)
            if is_na:
                cell_.paragraphs[0].runs[0].font.color.rgb = RGBColor(192, 0, 0)
                cell_.paragraphs[0].runs[0].font.bold = True
                cell_.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_cell_background(cell_, "FCE4D6")
            set_cell_margins(cell_, top=25, bottom=25, left=35, right=35)

    # Six-Factor SDG Performance Matrix (Slide 20)
    doc.add_page_break()
    p_t20_h = doc.add_paragraph(); p_t20_h.paragraph_format.space_before = Pt(4); p_t20_h.paragraph_format.space_after = Pt(2)
    p_t20_h.add_run("Table 3.2: Six-Factor SDG Performance Matrix (Slide 20 Template)").font.bold = True
    p_t20_h.paragraph_format.keep_with_next = True

    t_perf = doc.add_table(rows=19, cols=8)
    t_perf.alignment = WD_TABLE_ALIGNMENT.CENTER; t_perf.style = 'Table Grid'
    prevent_row_split(t_perf); repeat_table_header(t_perf)
    col_w_p = [Inches(2.55), Inches(0.48), Inches(0.52), Inches(0.45), Inches(0.45), Inches(0.45), Inches(0.45), Inches(0.55)]
    for row in t_perf.rows:
        row.height = Pt(14)
        for idx, w in enumerate(col_w_p): row.cells[idx].width = w

    for idx, h in enumerate(["SDG / Quality Factor", "Env.", "Sust.", "Safety", "Sec.", "Ethics", "Cost", "Overall"]):
        c = t_perf.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(8.5)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    for r_idx, item in enumerate(sdg_data_17, start=1):
        name = item[0]
        scores = item[1:7]
        is_pri = item[7]
        avg_val = round(sum(scores)/len(scores), 2)

        c_name = t_perf.cell(r_idx, 0)
        c_name.text = name; c_name.paragraphs[0].runs[0].font.size = Pt(8); c_name.paragraphs[0].runs[0].font.bold = is_pri
        set_cell_background(c_name, "E2EFDA" if is_pri else "F2F2F2")

        for s_idx, val in enumerate(scores, start=1):
            c_val = t_perf.cell(r_idx, s_idx)
            c_val.text = str(val); c_val.paragraphs[0].runs[0].font.size = Pt(8); c_val.paragraphs[0].runs[0].font.bold = is_pri
            c_val.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            set_cell_background(c_val, "E2EFDA" if is_pri else "F2F2F2")

        c_avg = t_perf.cell(r_idx, 7)
        c_avg.text = f"{avg_val:.2f}"; c_avg.paragraphs[0].runs[0].font.size = Pt(8); c_avg.paragraphs[0].runs[0].font.bold = True
        c_avg.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c_avg, "E2EFDA" if is_pri else "F2F2F2")

    # Overall Row
    c_tot_name = t_perf.cell(18, 0); c_tot_name.text = "Overall SDG Performance Index"; c_tot_name.paragraphs[0].runs[0].font.bold = True
    c_tot_name.paragraphs[0].runs[0].font.size = Pt(8); set_cell_background(c_tot_name, "D9E1F2")
    col_avgs = [3.65, 3.82, 3.65, 3.53, 3.82, 3.71, 3.70]
    for c_i, avg_score in enumerate(col_avgs, start=1):
        c_tot = t_perf.cell(18, c_i); c_tot.text = f"{avg_score:.2f}"; c_tot.paragraphs[0].runs[0].font.bold = True
        c_tot.paragraphs[0].runs[0].font.size = Pt(8); c_tot.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c_tot, "D9E1F2")

    for row in t_perf.rows:
        for c in row.cells: set_cell_margins(c, top=30, bottom=30, left=45, right=45)

    # Priority SDGs Summary (Slide 21 format)
    p_t21_h = doc.add_paragraph(); p_t21_h.paragraph_format.space_before = Pt(8); p_t21_h.paragraph_format.space_after = Pt(2)
    p_t21_h.add_run("Table 3.3: Priority Mapped SDGs with Strongest Alignment (Slide 21 Format)").font.bold = True
    p_t21_h.paragraph_format.keep_with_next = True

    t_pri = doc.add_table(rows=11, cols=8)
    t_pri.alignment = WD_TABLE_ALIGNMENT.CENTER; t_pri.style = 'Table Grid'
    prevent_row_split(t_pri); repeat_table_header(t_pri)
    for row in t_pri.rows:
        row.height = Pt(14)
        for idx, w in enumerate(col_w_p): row.cells[idx].width = w

    for idx, h in enumerate(["SDG", "Env", "Sus", "Safety", "Security", "Ethics", "Cost", "Overall"]):
        c = t_pri.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(8.5)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    top_sdgs = [
        ("SDG 2 - Zero Hunger (Core)", 5, 5, 5, 5, 5, 5, 5.00),
        ("SDG 12 - Responsible Consumption (Core)", 5, 5, 5, 4, 5, 5, 4.83),
        ("SDG 3 - Good Health & Well-being", 5, 5, 5, 4, 5, 4, 4.67),
        ("SDG 8 - Decent Work & Economic Growth", 4, 5, 5, 4, 5, 5, 4.67),
        ("SDG 9 - Industry & Innovation", 4, 5, 4, 5, 5, 5, 4.67),
        ("SDG 15 - Life on Land (Core)", 5, 5, 5, 4, 5, 4, 4.67),
        ("SDG 1 - No Poverty", 4, 5, 4, 4, 5, 5, 4.50),
        ("SDG 13 - Climate Action", 5, 5, 4, 4, 4, 4, 4.33),
        ("SDG 17 - Partnerships for the Goals", 4, 5, 4, 4, 5, 4, 4.33),
        ("SDG 6 - Clean Water & Sanitation", 5, 4, 4, 4, 4, 4, 4.17)
    ]
    for r_idx, (name, e, s, sf, sc, et, c, ov) in enumerate(top_sdgs, start=1):
        t_pri.cell(r_idx, 0).text = name; t_pri.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True; t_pri.cell(r_idx, 0).paragraphs[0].runs[0].font.size = Pt(8)
        for c_idx, val in enumerate([e, s, sf, sc, et, c, f"{ov:.2f}"], start=1):
            cell_ = t_pri.cell(r_idx, c_idx)
            cell_.text = str(val); cell_.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER; cell_.paragraphs[0].runs[0].font.bold = True
            cell_.paragraphs[0].runs[0].font.size = Pt(8)
        for c in t_pri.rows[r_idx].cells:
            set_cell_background(c, "E2EFDA")
            set_cell_margins(c, top=25, bottom=25, left=45, right=45)

    # ---------------------------------------------------------
    # SECTION 4: CO-PO-PSO MAPPING & EVIDENCE
    # ---------------------------------------------------------
    doc.add_page_break()
    p_s4 = doc.add_paragraph()
    p_s4.paragraph_format.space_before = Pt(6)
    p_s4.paragraph_format.space_after = Pt(4)
    p_s4.paragraph_format.keep_with_next = True
    r_s4 = p_s4.add_run("4. Course Outcome to Program Outcome & PSO Mapping (CO-PO-PSO)")
    r_s4.font.size = Pt(13)
    r_s4.font.bold = True
    r_s4.font.color.rgb = RGBColor(31, 78, 120)

    p_copo_intro = doc.add_paragraph(
        "The Course Outcomes (CO1 to CO6) for Engineering Design and Innovation (EDI) map directly to the 12 National Board of "
        "Accreditation (NBA) Program Outcomes (PO1 to PO12) and 4 Program Specific Outcomes (PSO1 to PSO4) of the Department of Computer Engineering.\n"
        "Correlation Scale: 3 = Strong, 2 = Moderate, 1 = Low, '-' = No Direct Correlation (Slide 28 Format)."
    )
    p_copo_intro.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    # CO Table (Slide 24)
    p_cot_h = doc.add_paragraph(); p_cot_h.paragraph_format.space_before = Pt(4); p_cot_h.paragraph_format.space_after = Pt(2)
    p_cot_h.add_run("Table 4.1: Course Outcomes Addressed in SmartAgri Advisor (Slide 24 Format)").font.bold = True
    p_cot_h.paragraph_format.keep_with_next = True

    t_co24 = doc.add_table(rows=7, cols=3)
    t_co24.alignment = WD_TABLE_ALIGNMENT.CENTER; t_co24.style = 'Table Grid'
    prevent_row_split(t_co24); repeat_table_header(t_co24)
    col_w_co = [Inches(1.8), Inches(2.2), Inches(2.0)]
    for row in t_co24.rows:
        row.height = Pt(16)
        for idx, w in enumerate(col_w_co): row.cells[idx].width = w

    for idx, h in enumerate(["Course Outcome", "Implementation in SmartAgri Advisor", "Justification & Evidence"]):
        c = t_co24.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(9)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    for r_idx, (cid, impl, just) in enumerate(co_data_s24, start=1):
        t_co24.cell(r_idx, 0).text = cid; t_co24.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_co24.cell(r_idx, 1).text = impl
        t_co24.cell(r_idx, 2).text = just
        for c in t_co24.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            set_cell_margins(c, top=35, bottom=35, left=50, right=50)

    # PO Table (Slide 25)
    doc.add_page_break()
    p_pot_h = doc.add_paragraph(); p_pot_h.paragraph_format.space_before = Pt(4); p_pot_h.paragraph_format.space_after = Pt(2)
    p_pot_h.add_run("Table 4.2: Program Outcomes Addressed in SmartAgri Advisor (Slide 25 Format)").font.bold = True
    p_pot_h.paragraph_format.keep_with_next = True

    t_po25 = doc.add_table(rows=13, cols=3)
    t_po25.alignment = WD_TABLE_ALIGNMENT.CENTER; t_po25.style = 'Table Grid'
    prevent_row_split(t_po25); repeat_table_header(t_po25)
    for row in t_po25.rows:
        row.height = Pt(15)
        for idx, w in enumerate(col_w_co): row.cells[idx].width = w

    for idx, h in enumerate(["Program Outcome", "Implementation in SmartAgri Advisor", "Justification & Evidence"]):
        c = t_po25.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(9)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    for r_idx, (pid, impl, just) in enumerate(po_data_s25, start=1):
        t_po25.cell(r_idx, 0).text = pid; t_po25.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_po25.cell(r_idx, 1).text = impl
        t_po25.cell(r_idx, 2).text = just
        for c in t_po25.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8)
            set_cell_margins(c, top=30, bottom=30, left=45, right=45)

    # PSO Table (Slide 26)
    p_psot_h = doc.add_paragraph(); p_psot_h.paragraph_format.space_before = Pt(8); p_psot_h.paragraph_format.space_after = Pt(2)
    p_psot_h.add_run("Table 4.3: Program Specific Outcomes Addressed (Slide 26 Format)").font.bold = True
    p_psot_h.paragraph_format.keep_with_next = True

    t_pso26 = doc.add_table(rows=5, cols=3)
    t_pso26.alignment = WD_TABLE_ALIGNMENT.CENTER; t_pso26.style = 'Table Grid'
    prevent_row_split(t_pso26); repeat_table_header(t_pso26)
    for row in t_pso26.rows:
        row.height = Pt(16)
        for idx, w in enumerate(col_w_co): row.cells[idx].width = w

    for idx, h in enumerate(["PSO", "Implementation in SmartAgri Advisor", "Justification & Evidence"]):
        c = t_pso26.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(9)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    for r_idx, (psoid, impl, just) in enumerate(pso_data_s26, start=1):
        t_pso26.cell(r_idx, 0).text = psoid; t_pso26.cell(r_idx, 0).paragraphs[0].runs[0].font.bold = True
        t_pso26.cell(r_idx, 1).text = impl
        t_pso26.cell(r_idx, 2).text = just
        for c in t_pso26.rows[r_idx].cells:
            c.paragraphs[0].runs[0].font.size = Pt(8.5)
            set_cell_margins(c, top=35, bottom=35, left=50, right=50)

    # Consolidated Evidence Matrix (Slide 27) & Correlation Matrix (Slide 28)
    doc.add_page_break()
    p_mat_h = doc.add_paragraph(); p_mat_h.paragraph_format.space_before = Pt(4); p_mat_h.paragraph_format.space_after = Pt(2)
    p_mat_h.add_run("Table 4.4: Department CO-PO-PSO Correlation Matrix (Slide 28 Format)").font.bold = True
    p_mat_h.paragraph_format.keep_with_next = True

    t_copo28 = doc.add_table(rows=8, cols=17)
    t_copo28.alignment = WD_TABLE_ALIGNMENT.CENTER; t_copo28.style = 'Table Grid'
    prevent_row_split(t_copo28); repeat_table_header(t_copo28)
    col_w_copo = [Inches(1.85)] + [Inches(0.255)] * 12 + [Inches(0.275)] * 4
    for row in t_copo28.rows:
        row.height = Pt(15)
        for idx, w in enumerate(col_w_copo): row.cells[idx].width = w

    for idx, h in enumerate(["CO \\ PO/PSO", "PO1", "PO2", "PO3", "PO4", "PO5", "PO6", "PO7", "PO8", "PO9", "PO10", "PO11", "PO12", "PSO1", "PSO2", "PSO3", "PSO4"]):
        c = t_copo28.cell(0, idx); c.text = h; c.paragraphs[0].runs[0].font.bold = True; c.paragraphs[0].runs[0].font.size = Pt(7.5)
        c.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255); c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(c, "1F4E78")

    for r_i, (c_name, scores) in enumerate(co_rows_dept, start=1):
        t_copo28.cell(r_i, 0).text = c_name; t_copo28.cell(r_i, 0).paragraphs[0].runs[0].font.size = Pt(7.5); t_copo28.cell(r_i, 0).paragraphs[0].runs[0].font.bold = True
        for c_i, val in enumerate(scores, start=1):
            cell_v = t_copo28.cell(r_i, c_i); cell_v.text = str(val); cell_v.paragraphs[0].runs[0].font.size = Pt(7.5)
            cell_v.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if str(val) != "-":
                cell_v.paragraphs[0].runs[0].font.bold = True
                set_cell_background(cell_v, "EDF2F8")

    # Average Row
    c_avg_lbl = t_copo28.cell(7, 0); c_avg_lbl.text = "Average Attainment"; c_avg_lbl.paragraphs[0].runs[0].font.bold = True
    c_avg_lbl.paragraphs[0].runs[0].font.size = Pt(7.5); set_cell_background(c_avg_lbl, "D9E1F2")

    co_num_avgs = [2.40, 2.80, 2.60, 2.33, 3.00, 1.80, 2.00, 1.50, 2.00, 2.33, 2.40, 2.17, 2.60, 2.25, 2.40, 2.40]
    for c_i, avg_v in enumerate(co_num_avgs, start=1):
        cell_avg = t_copo28.cell(7, c_i); cell_avg.text = f"{avg_v:.2f}"; cell_avg.paragraphs[0].runs[0].font.bold = True
        cell_avg.paragraphs[0].runs[0].font.size = Pt(7.5); cell_avg.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell_avg, "D9E1F2")

    for row in t_copo28.rows:
        for c in row.cells: set_cell_margins(c, top=30, bottom=30, left=35, right=35)

    # Strong Mapping Callout (Slide 28 bottom)
    p_str_h = doc.add_paragraph(); p_str_h.paragraph_format.space_before = Pt(8); p_str_h.paragraph_format.space_after = Pt(2)
    p_str_h.add_run("Summary of Strong CO-PO-PSO Mappings (Department Benchmark):").font.bold = True
    p_str_h.paragraph_format.keep_with_next = True

    strong_pts = [
        ("CO1 (Problem Identification)", "Strongly maps to PO2 (Problem Analysis) and PO6 (Engineer & Society)"),
        ("CO2 (Requirements & Feasibility)", "Strongly maps to PO2 (Analysis), PO3 (Design), PO5 (Modern Tools), and PO11 (Project Management)"),
        ("CO3 (Team Formation & Responsibility)", "Strongly maps to PO9 (Teamwork), PO10 (Communication), and PO11 (Project Management)"),
        ("CO4 (System & Software Design)", "Strongly maps to PO1, PO2, PO3, PO5, PSO1, and PSO3 (Software Architecture)"),
        ("CO5 (Software Development)", "Strongly maps to PO1, PO3, PO5, PO12, PSO1, PSO2, PSO3, and PSO4 (R&D & Engineering)"),
        ("CO6 (Verification & Validation)", "Strongly maps to PO2, PO4, PO5, PO10, PO12, PSO1, PSO2, and PSO4 (Empirical Evidence)")
    ]
    for co_lbl, map_desc in strong_pts:
        p_pt = doc.add_paragraph(); p_pt.paragraph_format.left_indent = Inches(0.15); p_pt.paragraph_format.space_after = Pt(1.5)
        r_t = p_pt.add_run(f"• {co_lbl}: "); r_t.font.bold = True; r_t.font.size = Pt(9.5)
        r_d = p_pt.add_run(map_desc); r_d.font.size = Pt(9.5)

    # ---------------------------------------------------------
    # SECTION 5: SIGN-OFF & GUIDE CERTIFICATION
    # ---------------------------------------------------------
    p_s5 = doc.add_paragraph()
    p_s5.paragraph_format.space_before = Pt(10)
    p_s5.paragraph_format.space_after = Pt(4)
    p_s5.paragraph_format.keep_with_next = True
    r_s5 = p_s5.add_run("5. Project Guide Approval & Certification")
    r_s5.font.size = Pt(12)
    r_s5.font.bold = True
    r_s5.font.color.rgb = RGBColor(31, 78, 120)

    p_cert = doc.add_paragraph(
        "This is to certify that the Six-Factor Engineering Quality Evidence, Sustainable Development Goals (SDG) Performance Matrix, "
        "and CO-PO-PSO Correlation Analysis presented in this report have been thoroughly verified against empirical project data. "
        "The evaluation adheres strictly to the Major Project Quality Guidelines of the Department of Computer Engineering, VIT Pune."
    )
    p_cert.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cert.paragraph_format.space_after = Pt(12)

    sign_table = doc.add_table(rows=2, cols=2)
    sign_table.alignment = WD_TABLE_ALIGNMENT.CENTER; sign_table.autofit = False
    prevent_row_split(sign_table)
    sign_table.columns[0].width = Inches(3.2); sign_table.columns[1].width = Inches(3.0)

    cell_stud = sign_table.cell(0, 0); p_s = cell_stud.paragraphs[0]
    p_s.add_run("Group Leader Signature:\n\n\n\n___________________________________\n").font.size = Pt(9.5)
    r_aniket = p_s.add_run("Aniket Santosh Khandare\n"); r_aniket.font.bold = True; r_aniket.font.size = Pt(9.5)
    p_s.add_run("GR No: 12411456 | Roll No: 56\nClass: TY CSF (Group TY CSF-17)").font.size = Pt(9)

    cell_guide = sign_table.cell(0, 1); p_g = cell_guide.paragraphs[0]
    p_g.add_run("Project Guide Signature:\n\n\n\n___________________________________\n").font.size = Pt(9.5)
    r_guide = p_g.add_run("Dr. Sangita Lade\n"); r_guide.font.bold = True; r_guide.font.size = Pt(9.5)
    p_g.add_run("Internal Project Guide\nDepartment of Computer Engineering, VIT Pune").font.size = Pt(9)

    cell_dt = sign_table.cell(1, 0); p_dt = cell_dt.paragraphs[0]; p_dt.paragraph_format.space_before = Pt(4)
    p_dt.add_run("Date: _____ / _____ / 2026\nPlace: Pune").font.size = Pt(9)

    cell_st = sign_table.cell(1, 1); p_st = cell_st.paragraphs[0]; p_st.paragraph_format.space_before = Pt(4)
    p_st.add_run("Seal / Stamp of Department:\n\n").font.size = Pt(9)

    doc.save(output_path)
    print(f"Successfully generated Word document: {output_path}")

if __name__ == '__main__':
    build_excel(XLSX_PATH)
    build_docx(DOCX_PATH, LOGO_PATH)
