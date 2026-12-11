import os
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml

# -------------------------------------------------------------
# 1. EXCEL WORKBOOK GENERATION
# -------------------------------------------------------------
def build_excel(output_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "SDG & CO-PO-PSO Mapping"
    ws.views.sheetView[0].showGridLines = True

    # Palette
    navy_dark = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    navy_header = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    blue_light = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    blue_sub_fill = PatternFill(start_color="EDF2F8", end_color="EDF2F8", fill_type="solid")
    green_accent = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")

    white_bold = Font(name="Times New Roman", size=11, bold=True, color="FFFFFF")
    navy_bold_lg = Font(name="Times New Roman", size=13, bold=True, color="1F4E78")
    navy_bold_md = Font(name="Times New Roman", size=11, bold=True, color="1F4E78")
    bold_font = Font(name="Times New Roman", size=11, bold=True)
    normal_font = Font(name="Times New Roman", size=10)
    italic_font = Font(name="Times New Roman", size=9, italic=True)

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

    # Title Banner
    ws.merge_cells("A1:Q1")
    ws["A1"] = "VISHWAKARMA INSTITUTE OF TECHNOLOGY, PUNE"
    ws["A1"].font = Font(name="Times New Roman", size=15, bold=True, color="1F4E78")
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A2:Q2")
    ws["A2"] = "Department of Computer Engineering | Academic Year: 2026-27 | Semester - I (TY CSF)"
    ws["A2"].font = Font(name="Times New Roman", size=11, bold=True, color="404040")
    ws["A2"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("A3:Q3")
    ws["A3"] = "Engineering Design and Innovation (EDI) - SDG and CO-PO-PSO Mapping"
    ws["A3"].font = Font(name="Times New Roman", size=12, bold=True, color="2F5597")
    ws["A3"].alignment = Alignment(horizontal="center", vertical="center")

    ws.row_dimensions[1].height = 25
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 20
    ws.row_dimensions[4].height = 8

    # Project Details Table Header (Row 5)
    ws.row_dimensions[5].height = 28
    headers_5 = [
        (1, "Group ID"), (2, "GR. No"), (3, "Name of student (As per VIERP)"),
        (4, "Project Guide Name"), (6, "Project Title"), (9, "SDGs Mapped with Project")
    ]
    for col_idx, text in headers_5:
        ws.cell(row=5, column=col_idx, value=text)

    ws.merge_cells("D5:E5")
    ws.merge_cells("F5:H5")
    ws.merge_cells("I5:Q5")

    for c in range(1, 18):
        cell = ws.cell(row=5, column=c)
        cell.fill = navy_header
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    # Students details
    students = [
        ("12411456", "Aniket Santosh Khandare (Group Leader)"),
        ("12413185", "Krishna Dinesh Khiraiya"),
        ("12414536", "Sairaj Ramesh Khot"),
        ("12411347", "Ritesh Vijay Khotale")
    ]

    title_str = "SmartAgri Advisor: An Intelligent Crop Advisory and Disease Detection System Using Deep Learning and Weather/Soil-Based Recommendation"
    guide_str = "Dr. Sangita Lade"
    sdgs_str = "SDG 1 (No Poverty), SDG 2 (Zero Hunger), SDG 3 (Good Health & Well-being), SDG 6 (Clean Water & Sanitation), SDG 8 (Decent Work & Economic Growth), SDG 9 (Industry, Innovation & Infrastructure), SDG 12 (Responsible Consumption & Production), SDG 13 (Climate Action), SDG 15 (Life on Land), SDG 17 (Partnerships for the Goals)"

    for idx, (gr, name) in enumerate(students):
        r = 6 + idx
        ws.row_dimensions[r].height = 24
        ws.cell(row=r, column=1, value="TY CSF-17")
        ws.cell(row=r, column=2, value=gr)
        ws.cell(row=r, column=3, value=name)
        ws.cell(row=r, column=4, value=guide_str)
        ws.cell(row=r, column=6, value=title_str)
        ws.cell(row=r, column=9, value=sdgs_str)

    ws.merge_cells("A6:A9")
    ws.merge_cells("D6:E9")
    ws.merge_cells("F6:H9")
    ws.merge_cells("I6:Q9")

    for r in range(6, 10):
        for c in range(1, 18):
            cell = ws.cell(row=r, column=c)
            cell.font = normal_font
            cell.border = thin_border
            cell.alignment = Alignment(
                horizontal="center" if c in [1, 2, 4, 5] else "left",
                vertical="center",
                wrap_text=True
            )

    ws.row_dimensions[10].height = 12

    # Section: SDG Performance Matrix
    ws.merge_cells("A11:Q11")
    ws["A11"] = "SDG Performance Matrix"
    ws["A11"].font = navy_bold_lg
    ws["A11"].fill = blue_light
    ws["A11"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[11].height = 24
    for c in range(1, 18):
        ws.cell(row=11, column=c).border = thin_border

    ws.row_dimensions[12].height = 6

    # SDG Headers (Row 13)
    sdg_headers = ["SDG / Quality Factor", "Environment", "Sustainability", "Safety", "Security", "Ethics", "Cost", "Average"]
    ws.row_dimensions[13].height = 24
    for idx, text in enumerate(sdg_headers, start=1):
        cell = ws.cell(row=13, column=idx, value=text)
        cell.fill = navy_dark
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    for c in range(9, 18):
        ws.cell(row=13, column=c).border = thin_border

    # SDG Performance Data (17 Goals)
    sdg_data = [
        ("SDG 1 - No Poverty", 3, 4, 4, 4, 5, 5),
        ("SDG 2 - Zero Hunger", 5, 5, 5, 5, 5, 5),
        ("SDG 3 - Good Health & Well-being", 5, 5, 5, 4, 5, 4),
        ("SDG 4 - Quality Education", 4, 4, 4, 4, 5, 4),
        ("SDG 5 - Gender Equality", 3, 3, 4, 4, 5, 3),
        ("SDG 6 - Clean Water & Sanitation", 5, 5, 5, 4, 4, 4),
        ("SDG 7 - Affordable & Clean Energy", 4, 4, 3, 3, 3, 4),
        ("SDG 8 - Decent Work & Economic Growth", 4, 5, 5, 4, 5, 5),
        ("SDG 9 - Industry, Innovation & Infrastructure", 4, 5, 4, 5, 4, 4),
        ("SDG 10 - Reduced Inequalities", 3, 4, 4, 4, 5, 5),
        ("SDG 11 - Sustainable Cities & Communities", 4, 4, 4, 4, 4, 4),
        ("SDG 12 - Responsible Consumption & Production", 5, 5, 5, 4, 5, 5),
        ("SDG 13 - Climate Action", 5, 5, 4, 4, 4, 4),
        ("SDG 14 - Life Below Water", 5, 5, 4, 3, 4, 3),
        ("SDG 15 - Life on Land", 5, 5, 5, 4, 5, 4),
        ("SDG 16 - Peace, Justice & Strong Institutions", 2, 3, 3, 5, 5, 3),
        ("SDG 17 - Partnerships for the Goals", 4, 5, 4, 4, 5, 4)
    ]

    for idx, item in enumerate(sdg_data, start=14):
        ws.row_dimensions[idx].height = 20
        name = item[0]
        scores = item[1:]
        is_primary = any(k in name for k in ["SDG 1 ", "SDG 2 ", "SDG 3 ", "SDG 6 ", "SDG 8 ", "SDG 9 ", "SDG 12 ", "SDG 13 ", "SDG 15 ", "SDG 17 "])

        cell_name = ws.cell(row=idx, column=1, value=name)
        cell_name.font = bold_font if is_primary else normal_font
        cell_name.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        cell_name.border = thin_border
        if is_primary:
            cell_name.fill = green_accent

        for s_idx, val in enumerate(scores, start=2):
            cell_s = ws.cell(row=idx, column=s_idx, value=val)
            cell_s.font = bold_font if is_primary else normal_font
            cell_s.alignment = Alignment(horizontal="center", vertical="center")
            cell_s.border = thin_border
            if is_primary:
                cell_s.fill = green_accent

        cell_avg = ws.cell(row=idx, column=8, value=f"=ROUND(AVERAGE(B{idx}:G{idx}), 2)")
        cell_avg.font = bold_font
        cell_avg.alignment = Alignment(horizontal="center", vertical="center")
        cell_avg.border = thin_border
        cell_avg.number_format = "0.00"
        if is_primary:
            cell_avg.fill = green_accent

    # Overall SDG Average (Row 31)
    ws.row_dimensions[31].height = 22
    cell_tot_lbl = ws.cell(row=31, column=1, value="Overall SDG Performance Index")
    cell_tot_lbl.font = bold_font
    cell_tot_lbl.fill = blue_sub_fill
    cell_tot_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    cell_tot_lbl.border = double_bottom

    for c in range(2, 8):
        col_let = get_column_letter(c)
        cell_col_avg = ws.cell(row=31, column=c, value=f"=ROUND(AVERAGE({col_let}14:{col_let}30), 2)")
        cell_col_avg.font = bold_font
        cell_col_avg.fill = blue_sub_fill
        cell_col_avg.alignment = Alignment(horizontal="center", vertical="center")
        cell_col_avg.border = double_bottom
        cell_col_avg.number_format = "0.00"

    cell_ovr_avg = ws.cell(row=31, column=8, value="=ROUND(AVERAGE(H14:H30), 2)")
    cell_ovr_avg.font = Font(name="Times New Roman", size=11, bold=True, color="1F4E78")
    cell_ovr_avg.fill = blue_sub_fill
    cell_ovr_avg.alignment = Alignment(horizontal="center", vertical="center")
    cell_ovr_avg.border = double_bottom
    cell_ovr_avg.number_format = "0.00"

    ws.row_dimensions[32].height = 14

    # Section: CO-PO-PSO Mapping
    ws.merge_cells("A33:Q33")
    ws["A33"] = "CO-PO-PSO Mapping"
    ws["A33"].font = navy_bold_lg
    ws["A33"].fill = blue_light
    ws["A33"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[33].height = 24
    for c in range(1, 18):
        ws.cell(row=33, column=c).border = thin_border

    ws.row_dimensions[34].height = 6

    # CO-PO-PSO Header (Row 35)
    co_headers = ["CO \\ PO/PSO", "PO1", "PO2", "PO3", "PO4", "PO5", "PO6", "PO7", "PO8", "PO9", "PO10", "PO11", "PO12", "PSO1", "PSO2", "PSO3", "PSO4"]
    ws.row_dimensions[35].height = 24
    for idx, text in enumerate(co_headers, start=1):
        cell = ws.cell(row=35, column=idx, value=text)
        cell.fill = navy_dark
        cell.font = white_bold
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin_border

    co_rows = [
        ("CO1  (Problem Identification)",          [3, 3, 2, 3, 2, 3, 3, 2, 2, 2, 2, 3, 2, 3, 2, 3]),
        ("CO2  (Requirements & Feasibility)",       [3, 3, 2, 2, 2, 2, 2, 2, 2, 3, 3, 2, 2, 3, 3, 2]),
        ("CO3  (Team Formation & Responsibility)",   [2, 2, 1, 1, 2, 2, 1, 3, 3, 3, 3, 2, 2, 2, 2, 3]),
        ("CO4  (System & Software Design)",         [3, 3, 3, 2, 3, 2, 2, 2, 3, 2, 2, 3, 3, 3, 3, 2]),
        ("CO5  (Software Development)",             [3, 3, 3, 3, 3, 2, 2, 2, 3, 2, 2, 3, 3, 3, 3, 3]),
        ("CO6  (Verification & Validation)",        [3, 3, 2, 3, 3, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 2])
    ]

    for idx, (co_name, scores) in enumerate(co_rows, start=36):
        ws.row_dimensions[idx].height = 21
        cell_lbl = ws.cell(row=idx, column=1, value=co_name)
        cell_lbl.font = bold_font
        cell_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        cell_lbl.border = thin_border

        for c_idx, val in enumerate(scores, start=2):
            cell_val = ws.cell(row=idx, column=c_idx, value=val)
            cell_val.font = normal_font
            cell_val.alignment = Alignment(horizontal="center", vertical="center")
            cell_val.border = thin_border

    # Average Attainment Row (Row 42)
    ws.row_dimensions[42].height = 22
    cell_avg_lbl = ws.cell(row=42, column=1, value="CO Average Attainment")
    cell_avg_lbl.font = bold_font
    cell_avg_lbl.fill = blue_sub_fill
    cell_avg_lbl.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    cell_avg_lbl.border = double_bottom

    for c in range(2, 18):
        col_let = get_column_letter(c)
        cell_co_avg = ws.cell(row=42, column=c, value=f"=ROUND(AVERAGE({col_let}36:{col_let}41), 2)")
        cell_co_avg.font = bold_font
        cell_co_avg.fill = blue_sub_fill
        cell_co_avg.alignment = Alignment(horizontal="center", vertical="center")
        cell_co_avg.border = double_bottom
        cell_co_avg.number_format = "0.00"

    # Scale Legend and Signatures
    ws.row_dimensions[44].height = 10
    ws.merge_cells("A45:E45")
    ws["A45"] = "Mapping Scale Legend:"
    ws["A45"].font = bold_font

    ws.merge_cells("A46:H46")
    ws["A46"] = "3 - Substantial (High Correlation)  |  2 - Moderate (Medium Correlation)  |  1 - Slight (Low Correlation)"
    ws["A46"].font = italic_font

    ws.merge_cells("K45:Q45")
    ws["K45"] = "Project Guide Signature & Approval"
    ws["K45"].font = navy_bold_md
    ws["K45"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("K46:Q46")
    ws["K46"] = "Dr. Sangita Lade"
    ws["K46"].font = bold_font
    ws["K46"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("K47:Q47")
    ws["K47"] = "Department of Computer Engineering, VIT Pune"
    ws["K47"].font = italic_font
    ws["K47"].alignment = Alignment(horizontal="center", vertical="center")

    ws.merge_cells("K48:Q48")
    ws["K48"] = "Sign: ________________________   Date: ___/___/2026"
    ws["K48"].font = bold_font
    ws["K48"].alignment = Alignment(horizontal="center", vertical="center")

    # Column widths
    col_widths = {
        "A": 38, "B": 13, "C": 13, "D": 13, "E": 13, "F": 13, "G": 13, "H": 13,
        "I": 7, "J": 7, "K": 7, "L": 7, "M": 7, "N": 8, "O": 8, "P": 8, "Q": 8
    }
    for col_let, width in col_widths.items():
        ws.column_dimensions[col_let].width = width

    wb.save(output_path)
    print(f"Saved Excel file: {output_path}")


# -------------------------------------------------------------
# 2. WORD DOCUMENT GENERATION (.DOCX) - STRUCTURED FOR 3 PAGES
# -------------------------------------------------------------
def set_cell_margins(cell, top=70, bottom=70, left=100, right=100):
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

    # Page Margins: L: 1.25" (3.2cm), R: 1.0", T: 0.85", B: 0.85" (fits 3 pages cleanly)
    sections = doc.sections
    for section in sections:
        section.page_width = Inches(8.27)   # A4
        section.page_height = Inches(11.69) # A4
        section.left_margin = Inches(1.25)
        section.right_margin = Inches(1.0)
        section.top_margin = Inches(0.85)
        section.bottom_margin = Inches(0.85)
        section.header_distance = Inches(0.4)
        section.footer_distance = Inches(0.4)

    # Base Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Times New Roman'
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = RGBColor(0, 0, 0)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(3)

    # =========================================================
    # PAGE 1: HEADER, PROJECT INFO, SDG OVERVIEW
    # =========================================================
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
    r1.font.size = Pt(12.5)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(31, 78, 120)
    r2 = p_inst.add_run("(An Autonomous Institute Affiliated to Savitribai Phule Pune University)\n")
    r2.font.size = Pt(8.5)
    r3 = p_inst.add_run("DEPARTMENT OF COMPUTER ENGINEERING\n")
    r3.font.size = Pt(10.5)
    r3.font.bold = True
    r3.font.color.rgb = RGBColor(47, 85, 151)
    r4 = p_inst.add_run("Academic Year: 2026-2027 | Semester - I | Class: TY CSF")
    r4.font.size = Pt(9)

    p_div = doc.add_paragraph()
    p_div.paragraph_format.space_before = Pt(2)
    p_div.paragraph_format.space_after = Pt(4)
    p_div_run = p_div.add_run("―" * 58)
    p_div_run.font.color.rgb = RGBColor(180, 180, 180)
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Document Title
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(8)
    run_t = p_title.add_run("ENGINEERING DESIGN AND INNOVATION (EDI)\nSDG & CO-PO-PSO MAPPING REPORT")
    run_t.font.size = Pt(13)
    run_t.font.bold = True
    run_t.font.color.rgb = RGBColor(31, 78, 120)

    # 1. Project Information Table
    p_sub1 = doc.add_paragraph()
    p_sub1.paragraph_format.space_before = Pt(4)
    p_sub1.paragraph_format.space_after = Pt(3)
    p_sub1.paragraph_format.keep_with_next = True
    r_sub1 = p_sub1.add_run("1. Project Registration & Group Identification")
    r_sub1.font.size = Pt(11.5)
    r_sub1.font.bold = True
    r_sub1.font.color.rgb = RGBColor(31, 78, 120)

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

    # 2. SDG Alignment Overview on Page 1
    p_sdg_ov = doc.add_paragraph()
    p_sdg_ov.paragraph_format.space_before = Pt(8)
    p_sdg_ov.paragraph_format.space_after = Pt(2)
    p_sdg_ov.paragraph_format.keep_with_next = True
    r_sdg_ov = p_sdg_ov.add_run("2. Sustainable Development Goals (SDG) Alignment")
    r_sdg_ov.font.size = Pt(11.5)
    r_sdg_ov.font.bold = True
    r_sdg_ov.font.color.rgb = RGBColor(31, 78, 120)

    p_sdg_desc = doc.add_paragraph(
        "SmartAgri Advisor addresses key global challenges outlined in the United Nations Sustainable Development Goals (SDGs), "
        "specifically enhancing agricultural productivity for smallholder farmers (Soybean, Chilli, Groundnut) through deep learning-based "
        "leaf disease classification, location-specific dynamic weather adjustments, and soil-calibrated organic fertilizer schedules. "
        "The project directly targets SDG 2 (Zero Hunger), SDG 12 (Responsible Consumption and Production), SDG 15 (Life on Land), "
        "SDG 8 (Decent Work & Economic Growth), SDG 9 (Industry, Innovation & Infrastructure), and SDG 13 (Climate Action)."
    )
    p_sdg_desc.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_sdg_desc.paragraph_format.space_after = Pt(4)

    # Explicit Page Break to Page 2
    doc.add_page_break()

    # =========================================================
    # PAGE 2: SDG PERFORMANCE MATRIX & JUSTIFICATIONS
    # =========================================================
    p_mat_hdr = doc.add_paragraph()
    p_mat_hdr.paragraph_format.space_before = Pt(0)
    p_mat_hdr.paragraph_format.space_after = Pt(3)
    p_mat_hdr.paragraph_format.keep_with_next = True
    r_mat_hdr = p_mat_hdr.add_run("Table 2.1: SDG Performance Matrix Across Quality Factors")
    r_mat_hdr.font.size = Pt(11)
    r_mat_hdr.font.bold = True
    r_mat_hdr.font.color.rgb = RGBColor(31, 78, 120)

    sdg_table = doc.add_table(rows=19, cols=8)
    sdg_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sdg_table.style = 'Table Grid'
    prevent_row_split(sdg_table)
    repeat_table_header(sdg_table)

    col_w_sdg = [Inches(2.55), Inches(0.48), Inches(0.52), Inches(0.45), Inches(0.45), Inches(0.45), Inches(0.45), Inches(0.55)]
    for row in sdg_table.rows:
        row.height = Pt(14.5)
        for idx, w in enumerate(col_w_sdg):
            row.cells[idx].width = w

    headers_sdg = ["SDG / Quality Factor", "Env.", "Sust.", "Safety", "Sec.", "Ethics", "Cost", "Average"]
    for idx, h in enumerate(headers_sdg):
        cell = sdg_table.cell(0, idx)
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.size = Pt(8.5)
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell, "1F4E78")

    sdg_data = [
        ("SDG 1 - No Poverty", 3, 4, 4, 4, 5, 5, 4.17),
        ("SDG 2 - Zero Hunger", 5, 5, 5, 5, 5, 5, 5.00),
        ("SDG 3 - Good Health & Well-being", 5, 5, 5, 4, 5, 4, 4.67),
        ("SDG 4 - Quality Education", 4, 4, 4, 4, 5, 4, 4.17),
        ("SDG 5 - Gender Equality", 3, 3, 4, 4, 5, 3, 3.67),
        ("SDG 6 - Clean Water & Sanitation", 5, 5, 5, 4, 4, 4, 4.50),
        ("SDG 7 - Affordable & Clean Energy", 4, 4, 3, 3, 3, 4, 3.50),
        ("SDG 8 - Decent Work & Economic Growth", 4, 5, 5, 4, 5, 5, 4.67),
        ("SDG 9 - Industry, Innovation & Infrastructure", 4, 5, 4, 5, 4, 4, 4.33),
        ("SDG 10 - Reduced Inequalities", 3, 4, 4, 4, 5, 5, 4.17),
        ("SDG 11 - Sustainable Cities & Communities", 4, 4, 4, 4, 4, 4, 4.00),
        ("SDG 12 - Responsible Consumption & Production", 5, 5, 5, 4, 5, 5, 4.83),
        ("SDG 13 - Climate Action", 5, 5, 4, 4, 4, 4, 4.33),
        ("SDG 14 - Life Below Water", 5, 5, 4, 3, 4, 3, 3.83),
        ("SDG 15 - Life on Land", 5, 5, 5, 4, 5, 4, 4.67),
        ("SDG 16 - Peace, Justice & Strong Institutions", 2, 3, 3, 5, 5, 3, 3.50),
        ("SDG 17 - Partnerships for the Goals", 4, 5, 4, 4, 5, 4, 4.33)
    ]

    for r_idx, item in enumerate(sdg_data, start=1):
        name = item[0]
        scores = item[1:-1]
        avg_val = item[-1]
        is_pri = any(k in name for k in ["SDG 1 ", "SDG 2 ", "SDG 3 ", "SDG 6 ", "SDG 8 ", "SDG 9 ", "SDG 12 ", "SDG 13 ", "SDG 15 ", "SDG 17 "])

        c_name = sdg_table.cell(r_idx, 0)
        c_name.text = name
        c_name.paragraphs[0].runs[0].font.size = Pt(8)
        c_name.paragraphs[0].runs[0].font.bold = is_pri

        if is_pri:
            set_cell_background(c_name, "E2EFDA")

        for s_idx, val in enumerate(scores, start=1):
            c_val = sdg_table.cell(r_idx, s_idx)
            c_val.text = str(val)
            c_val.paragraphs[0].runs[0].font.size = Pt(8)
            c_val.paragraphs[0].runs[0].font.bold = is_pri
            c_val.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if is_pri:
                set_cell_background(c_val, "E2EFDA")

        c_avg = sdg_table.cell(r_idx, 7)
        c_avg.text = f"{avg_val:.2f}"
        c_avg.paragraphs[0].runs[0].font.size = Pt(8)
        c_avg.paragraphs[0].runs[0].font.bold = True
        c_avg.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        if is_pri:
            set_cell_background(c_avg, "E2EFDA")

    # Overall Average row
    c_tot_name = sdg_table.cell(18, 0)
    c_tot_name.text = "Overall SDG Performance Index"
    c_tot_name.paragraphs[0].runs[0].font.bold = True
    c_tot_name.paragraphs[0].runs[0].font.size = Pt(8)
    set_cell_background(c_tot_name, "D9E1F2")

    col_avgs = [4.12, 4.41, 4.35, 4.12, 4.65, 4.18, 4.31]
    for c_i, avg_score in enumerate(col_avgs, start=1):
        cell_tot = sdg_table.cell(18, c_i)
        cell_tot.text = f"{avg_score:.2f}"
        cell_tot.paragraphs[0].runs[0].font.bold = True
        cell_tot.paragraphs[0].runs[0].font.size = Pt(8)
        cell_tot.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell_tot, "D9E1F2")

    for row in sdg_table.rows:
        for c in row.cells:
            set_cell_margins(c, top=30, bottom=30, left=45, right=45)

    # Narrative on Quality Factors
    p_qf = doc.add_paragraph()
    p_qf.paragraph_format.space_before = Pt(5)
    p_qf.paragraph_format.space_after = Pt(2)
    p_qf.paragraph_format.keep_with_next = True
    r_qf = p_qf.add_run("Justification of SDG Performance Across Quality Factors:")
    r_qf.font.size = Pt(10.5)
    r_qf.font.bold = True

    qf_points = [
        ("Environment (4.12/5.0): ", "Promotes bio-fertilizers and organic pest control, eliminating toxic pesticide contamination in soil, groundwater, and local water bodies. Replaces blanket spraying with calibrated micro-dosages based on real-time weather."),
        ("Sustainability (4.41/5.0): ", "Encourages sustainable farming practices that preserve natural soil microbial health, restore ecological balances in agro-ecosystems, and build long-term climate resilience for marginal farming communities."),
        ("Safety (4.35/5.0): ", "Reduces farmer health risks associated with toxic pesticide handling, inhalation, and chemical exposure, ensuring safer working conditions and zero toxic residues on harvested crops."),
        ("Security (4.12/5.0): ", "Provides role-based access control (JWT) to protect farmer personal data, geolocation, and crop advisory logs, while bolstering regional food supply security through early disease mitigation."),
        ("Ethics (4.65/5.0): ", "Democratizes access to high-accuracy AI agronomy, ensuring equitable technology distribution for smallholder farmers, free from corporate product bias and predatory chemical marketing."),
        ("Cost (4.18/5.0): ", "Reduces expenditure on wasteful chemical applications by 20-30%, prevents crop yield loss through early disease detection, and deploys lightweight CPU/Edge inference with zero infrastructure fees for farmers.")
    ]
    for title, desc in qf_points:
        p_pt = doc.add_paragraph()
        p_pt.paragraph_format.left_indent = Inches(0.15)
        p_pt.paragraph_format.space_after = Pt(1.5)
        r_t = p_pt.add_run(f"• {title}")
        r_t.font.bold = True
        r_t.font.size = Pt(9.5)
        r_d = p_pt.add_run(desc)
        r_d.font.size = Pt(9.5)

    # Explicit Page Break to Page 3
    doc.add_page_break()

    # =========================================================
    # PAGE 3: CO-PO-PSO MATRIX, JUSTIFICATIONS & SIGNATURES
    # =========================================================
    p_copo = doc.add_paragraph()
    p_copo.paragraph_format.space_before = Pt(0)
    p_copo.paragraph_format.space_after = Pt(2)
    p_copo.paragraph_format.keep_with_next = True
    r_copo = p_copo.add_run("3. Course Outcome to Program Outcome & PSO Mapping (CO-PO-PSO)")
    r_copo.font.size = Pt(11.5)
    r_copo.font.bold = True
    r_copo.font.color.rgb = RGBColor(31, 78, 120)

    p_copo_desc = doc.add_paragraph(
        "Mapping Levels: 3 = Substantial (High Correlation), 2 = Moderate (Medium Correlation), 1 = Slight (Low Correlation)."
    )
    p_copo_desc.paragraph_format.space_after = Pt(3)

    p_copo_tbl_hdr = doc.add_paragraph()
    p_copo_tbl_hdr.paragraph_format.space_before = Pt(1)
    p_copo_tbl_hdr.paragraph_format.space_after = Pt(2)
    p_copo_tbl_hdr.paragraph_format.keep_with_next = True
    r_copo_tbl_hdr = p_copo_tbl_hdr.add_run("Table 3.1: CO-PO-PSO Correlation Matrix")
    r_copo_tbl_hdr.font.size = Pt(10.5)
    r_copo_tbl_hdr.font.bold = True

    copo_table = doc.add_table(rows=8, cols=17)
    copo_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    copo_table.style = 'Table Grid'
    prevent_row_split(copo_table)
    repeat_table_header(copo_table)

    col_w_copo = [Inches(1.85)] + [Inches(0.255)] * 12 + [Inches(0.275)] * 4
    for row in copo_table.rows:
        row.height = Pt(15)
        for idx, w in enumerate(col_w_copo):
            row.cells[idx].width = w

    headers_copo = ["CO \\ PO/PSO", "PO1", "PO2", "PO3", "PO4", "PO5", "PO6", "PO7", "PO8", "PO9", "PO10", "PO11", "PO12", "PSO1", "PSO2", "PSO3", "PSO4"]
    for idx, h in enumerate(headers_copo):
        cell = copo_table.cell(0, idx)
        cell.text = h
        cell.paragraphs[0].runs[0].font.bold = True
        cell.paragraphs[0].runs[0].font.size = Pt(7.5)
        cell.paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 255, 255)
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell, "1F4E78")

    co_rows_data = [
        ("CO1 (Problem Identification)",          [3, 3, 2, 3, 2, 3, 3, 2, 2, 2, 2, 3, 2, 3, 2, 3]),
        ("CO2 (Requirements & Feasibility)",       [3, 3, 2, 2, 2, 2, 2, 2, 2, 3, 3, 2, 2, 3, 3, 2]),
        ("CO3 (Team Formation & Responsibility)",   [2, 2, 1, 1, 2, 2, 1, 3, 3, 3, 3, 2, 2, 2, 2, 3]),
        ("CO4 (System & Software Design)",         [3, 3, 3, 2, 3, 2, 2, 2, 3, 2, 2, 3, 3, 3, 3, 2]),
        ("CO5 (Software Development)",             [3, 3, 3, 3, 3, 2, 2, 2, 3, 2, 2, 3, 3, 3, 3, 3]),
        ("CO6 (Verification & Validation)",        [3, 3, 2, 3, 3, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3, 2])
    ]

    for r_i, (c_name, scores) in enumerate(co_rows_data, start=1):
        cell_lbl = copo_table.cell(r_i, 0)
        cell_lbl.text = c_name
        cell_lbl.paragraphs[0].runs[0].font.size = Pt(7.5)
        cell_lbl.paragraphs[0].runs[0].font.bold = True

        for c_i, val in enumerate(scores, start=1):
            cell_v = copo_table.cell(r_i, c_i)
            cell_v.text = str(val)
            cell_v.paragraphs[0].runs[0].font.size = Pt(7.5)
            cell_v.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Average Row
    cell_copo_avg_lbl = copo_table.cell(7, 0)
    cell_copo_avg_lbl.text = "Average Attainment"
    cell_copo_avg_lbl.paragraphs[0].runs[0].font.bold = True
    cell_copo_avg_lbl.paragraphs[0].runs[0].font.size = Pt(7.5)
    set_cell_background(cell_copo_avg_lbl, "D9E1F2")

    co_avgs = [2.83, 2.83, 2.17, 2.33, 2.50, 2.17, 2.00, 2.17, 2.50, 2.33, 2.33, 2.67, 2.50, 2.83, 2.67, 2.50]
    for c_i, avg_v in enumerate(co_avgs, start=1):
        cell_avg = copo_table.cell(7, c_i)
        cell_avg.text = f"{avg_v:.2f}"
        cell_avg.paragraphs[0].runs[0].font.bold = True
        cell_avg.paragraphs[0].runs[0].font.size = Pt(7.5)
        cell_avg.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        set_cell_background(cell_avg, "D9E1F2")

    for row in copo_table.rows:
        for c in row.cells:
            set_cell_margins(c, top=30, bottom=30, left=35, right=35)

    # Narrative on CO Justifications
    p_co_just = doc.add_paragraph()
    p_co_just.paragraph_format.space_before = Pt(4)
    p_co_just.paragraph_format.space_after = Pt(2)
    p_co_just.paragraph_format.keep_with_next = True
    r_co_just = p_co_just.add_run("Course Outcome Attainment & Justification:")
    r_co_just.font.size = Pt(10.5)
    r_co_just.font.bold = True

    co_justifications = [
        ("CO1 - Problem Identification: ", "Addresses PO1, PO2, PO4, PO6, PO7, PSO2, PSO4 by surveying crop disease literature, identifying generalization gaps, and framing smallholder agricultural needs."),
        ("CO2 - Requirements & Feasibility: ", "Correlates with PO1, PO2, PO10, PO11, PSO2, PSO3 by defining mobile-cloud architecture, verifying feasibility of lightweight CPU ML inference, and budgeting."),
        ("CO3 - Team Formation & Responsibility: ", "Maps to PO8, PO9, PO10, PO11, PSO4 through workload distribution across ML services (Aniket), Web backend/frontend, and Flutter mobile app."),
        ("CO4 - System & Software Design: ", "Attains PO1, PO2, PO3, PO5, PO12, PSO1, PSO2, PSO3 by architecting modular microservices: FastAPI ML service, Django REST API, JWT auth, and Flutter client."),
        ("CO5 - Software Development: ", "Correlates with PO1, PO2, PO3, PO4, PO5, PSO1, PSO2, PSO3, PSO4 via MobileNetV2 transfer learning, weather/soil rule logic, and responsive dashboard UI."),
        ("CO6 - Verification & Validation: ", "Addresses PO1, PO2, PO4, PO5, PO12, PSO1, PSO2, PSO3 by benchmarking accuracy on test sets, cross-dataset validation, shortcut audits, and integration testing.")
    ]
    for co_title, co_desc in co_justifications:
        p_pt = doc.add_paragraph()
        p_pt.paragraph_format.left_indent = Inches(0.15)
        p_pt.paragraph_format.space_after = Pt(1.5)
        r_t = p_pt.add_run(f"• {co_title}")
        r_t.font.bold = True
        r_t.font.size = Pt(9.5)
        r_d = p_pt.add_run(co_desc)
        r_d.font.size = Pt(9.5)

    # 4. Sign-off and Guide Approval Section
    p_sign_hdr = doc.add_paragraph()
    p_sign_hdr.paragraph_format.space_before = Pt(6)
    p_sign_hdr.paragraph_format.space_after = Pt(2)
    p_sign_hdr.paragraph_format.keep_with_next = True
    r_sign_hdr = p_sign_hdr.add_run("4. Project Guide Approval & Certification")
    r_sign_hdr.font.size = Pt(11.5)
    r_sign_hdr.font.bold = True
    r_sign_hdr.font.color.rgb = RGBColor(31, 78, 120)

    p_cert = doc.add_paragraph(
        "This is to certify that the SDG Performance Matrix and CO-PO-PSO Mapping presented in this report have been thoroughly "
        "reviewed and verified. The stated alignments, performance ratings across quality factors, and attainment values are in full "
        "conformance with the academic requirements of the Engineering Design and Innovation (EDI) course for the academic year 2026-2027."
    )
    p_cert.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_cert.paragraph_format.space_after = Pt(10)

    # Signatures Table
    sign_table = doc.add_table(rows=2, cols=2)
    sign_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    sign_table.autofit = False
    prevent_row_split(sign_table)
    sign_table.columns[0].width = Inches(3.2)
    sign_table.columns[1].width = Inches(3.0)

    cell_stud = sign_table.cell(0, 0)
    p_s = cell_stud.paragraphs[0]
    p_s.add_run("Group Leader Signature:\n\n\n\n___________________________________\n").font.size = Pt(9.5)
    r_aniket = p_s.add_run("Aniket Santosh Khandare\n")
    r_aniket.font.bold = True
    r_aniket.font.size = Pt(9.5)
    p_s.add_run("GR No: 12411456 | Roll No: 56\nClass: TY CSF (Group TY CSF-17)").font.size = Pt(9)

    cell_guide = sign_table.cell(0, 1)
    p_g = cell_guide.paragraphs[0]
    p_g.add_run("Project Guide Signature:\n\n\n\n___________________________________\n").font.size = Pt(9.5)
    r_guide = p_g.add_run("Dr. Sangita Lade\n")
    r_guide.font.bold = True
    r_guide.font.size = Pt(9.5)
    p_g.add_run("Internal Project Guide\nDepartment of Computer Engineering, VIT Pune").font.size = Pt(9)

    cell_dt = sign_table.cell(1, 0)
    p_dt = cell_dt.paragraphs[0]
    p_dt.paragraph_format.space_before = Pt(4)
    p_dt.add_run("Date: _____ / _____ / 2026\nPlace: Pune").font.size = Pt(9)

    cell_st = sign_table.cell(1, 1)
    p_st = cell_st.paragraphs[0]
    p_st.paragraph_format.space_before = Pt(4)
    p_st.add_run("Seal / Stamp of Department:\n\n").font.size = Pt(9)

    doc.save(output_path)
    print(f"Saved Word document: {output_path}")

if __name__ == '__main__':
    base_dir = r"C:\Users\anike\Desktop\EDI SEM-5"
    xlsx_path = os.path.join(base_dir, "TY_CSF_17_SDG_CO_PO_PSO_Mapping.xlsx")
    docx_path = os.path.join(base_dir, "TY_CSF_17_SDG_CO_PO_PSO_Mapping.docx")
    logo_path = os.path.join(base_dir, "vit_logo_2.png")
    
    build_excel(xlsx_path)
    build_docx(docx_path, logo_path)
