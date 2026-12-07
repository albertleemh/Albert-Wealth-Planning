#!/usr/bin/env python3
"""Build a Word (.docx) security assessment report from a findings JSON file.

Usage: python3 build_report.py findings.json security/Security_Assessment_Report.docx
"""
import json
import sys
from collections import Counter
from pathlib import Path

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor
except ImportError:
    sys.exit("python-docx is required: pip install python-docx")

SEVERITIES = ["Critical", "High", "Medium", "Low", "Info"]
SEV_COLOURS = {"Critical": "7B1E1E", "High": "C0392B", "Medium": "D68910", "Low": "2E86C1", "Info": "7F8C8D"}
NAVY = RGBColor(0x0B, 0x1F, 0x3A)


def shade(cell, hex_fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def set_cell(cell, text, bold=False, white=False):
    cell.text = ""
    run = cell.paragraphs[0].add_run(str(text))
    run.bold = bold
    if white:
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)


def table(doc, headers, rows, header_fill="0B1F3A"):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        set_cell(t.rows[0].cells[i], h, bold=True, white=True)
        shade(t.rows[0].cells[i], header_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            set_cell(cells[i], val)
    return t


def bullets(doc, items):
    for item in items or []:
        doc.add_paragraph(str(item), style="List Bullet")


def main(src, out):
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    findings = sorted(
        data.get("findings", []),
        key=lambda f: SEVERITIES.index(f.get("severity", "Info")) if f.get("severity") in SEVERITIES else 99,
    )

    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)
    for lvl in (1, 2):
        doc.styles[f"Heading {lvl}"].font.color.rgb = NAVY

    title = doc.add_heading(data.get("title", "Security Assessment Report"), level=0)
    title.runs[0].font.color.rgb = NAVY
    meta = [
        ("Target", data.get("target", "")),
        ("Commit", data.get("commit", "")),
        ("Date", data.get("date", "")),
        ("Assessor", data.get("assessor", "")),
        ("Overall risk", data.get("overall_risk", "")),
    ]
    table(doc, ["Item", "Detail"], [m for m in meta if m[1]])

    doc.add_heading("1. Executive summary", level=1)
    doc.add_paragraph(data.get("executive_summary", ""))
    counts = Counter(f.get("severity", "Info") for f in findings)
    t = table(doc, SEVERITIES, [[counts.get(s, 0) for s in SEVERITIES]])
    for i, s in enumerate(SEVERITIES):
        shade(t.rows[0].cells[i], SEV_COLOURS[s])

    doc.add_heading("2. Scope", level=1)
    bullets(doc, data.get("scope"))
    doc.add_heading("3. Methodology", level=1)
    bullets(doc, data.get("methodology"))

    doc.add_heading("4. Findings overview", level=1)
    if findings:
        table(doc, ["ID", "Title", "Severity", "Location"],
              [[f.get("id", ""), f.get("title", ""), f.get("severity", ""), f.get("location", "")] for f in findings])
    else:
        doc.add_paragraph("No vulnerabilities were identified in scope.")

    doc.add_heading("5. Detailed findings", level=1)
    for f in findings:
        doc.add_heading(f"{f.get('id', '')}: {f.get('title', '')}", level=2)
        sev = f.get("severity", "Info")
        t = doc.add_table(rows=0, cols=2)
        t.style = "Table Grid"
        for label, key in [("Severity", "severity"), ("Location", "location"), ("Evidence", "evidence"),
                           ("Impact", "impact"), ("Recommendation", "recommendation")]:
            cells = t.add_row().cells
            set_cell(cells[0], label, bold=True)
            shade(cells[0], "EAEFF5")
            set_cell(cells[1], f.get(key, ""), white=(key == "severity"), bold=(key == "severity"))
            if key == "severity":
                shade(cells[1], SEV_COLOURS.get(sev, "7F8C8D"))
        doc.add_paragraph()

    doc.add_heading("6. Controls verified", level=1)
    bullets(doc, data.get("controls_verified"))
    doc.add_heading("7. Prioritised recommendations", level=1)
    for item in data.get("recommendations", []):
        doc.add_paragraph(str(item), style="List Number")

    doc.add_paragraph().add_run(
        "This assessment is a point-in-time static review of the repository at the commit above. "
        "It is not a penetration test and does not cover the hosting platform or form-processing provider."
    ).italic = True

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    doc.save(out)
    print(f"Wrote {out} ({len(findings)} findings)")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
