#!/usr/bin/env python3
"""
Build a Security Assessment Report (.docx) from a findings JSON file.

Usage:
    python3 .claude/skills/cyber-security/scripts/build_report.py FINDINGS.json OUTPUT.docx

The JSON is the output of scan_site.py after the agent's review. Optional
top-level keys the agent adds: "title", "prepared_by", "executive_summary"
(string), "scope" (list of strings), "methodology" (list of strings),
"limitations" (list of strings). Findings may carry "source": "manual".

Needs python-docx:  pip install python-docx
"""
import json
import sys

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt, RGBColor, Cm
except ImportError:
    sys.exit("python-docx is not installed. Run: pip install python-docx")

SEVERITIES = ["Critical", "High", "Medium", "Low", "Info"]
SEV_FILL = {"Critical": "7A1020", "High": "C0262D", "Medium": "E8833A", "Low": "F2C94C", "Info": "7CA6D8"}
SEV_TEXT = {"Critical": "FFFFFF", "High": "FFFFFF", "Medium": "1F2340", "Low": "1F2340", "Info": "1F2340"}
INK = RGBColor(0x23, 0x26, 0x3F)
MUTED = RGBColor(0x5B, 0x60, 0x78)

DEFAULT_SCOPE = [
    "index.html: the full public website (HTML, CSS and JavaScript)",
    "robots.txt and sitemap.xml",
    "GitHub Actions deploy workflow (.github/workflows)",
    "Claude Code project configuration (.claude/settings.json and hooks)",
    "All files tracked in the git repository (secrets and sensitive files)",
]
DEFAULT_METHOD = [
    "Automated static analysis with scan_site.py (secrets, third-party code, transport security, forms, browser storage, CI/CD).",
    "Manual review of the page's JavaScript, forms and data flows by the security-scanner agent.",
    "Findings rated Critical / High / Medium / Low / Info by likelihood and impact (see Appendix A).",
]
DEFAULT_LIMITS = [
    "Static review only: no penetration testing, load testing or testing of third-party services (GitHub, Formspree, Google Fonts).",
    "The live site's HTTP response headers were not fetched; findings about headers are based on GitHub Pages' documented behaviour.",
    "This report reflects the repository at the scan date; later changes are not covered.",
]


def shade(cell, hex_fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def cell_text(cell, text, bold=False, color=None, size=10):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text))
    run.bold = bold
    run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def sev_cell(cell, sev):
    shade(cell, SEV_FILL.get(sev, "DDDDDD"))
    cell_text(cell, sev, bold=True, color=SEV_TEXT.get(sev, "000000"))


def header_row(table, labels):
    for cell, label in zip(table.rows[0].cells, labels):
        shade(cell, "23263F")
        cell_text(cell, label, bold=True, color="FFFFFF")


def widths(table, cms):
    table.autofit = False
    for col, w in zip(table.columns, cms):
        col.width = Cm(w)
    for row in table.rows:
        for cell, w in zip(row.cells, cms):
            cell.width = Cm(w)


def overall_rating(findings):
    for sev in SEVERITIES[:4]:
        if any(f["severity"] == sev for f in findings):
            return sev
    return "Low"


def bullets(doc, items):
    for it in items:
        doc.add_paragraph(it, style="List Bullet")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
    findings = data.get("findings", [])
    passed = data.get("passed", [])
    counts = {s: sum(1 for x in findings if x["severity"] == s) for s in SEVERITIES}
    rating = overall_rating(findings)

    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Cm(2.2)
        sec.top_margin = sec.bottom_margin = Cm(2)
        footer = sec.footer.paragraphs[0]
        footer.text = f"Security Assessment Report · {data.get('target', '')} · {data.get('scan_date', '')} · Confidential"
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        footer.runs[0].font.size = Pt(8)
        footer.runs[0].font.color.rgb = MUTED

    # ---- Title page ----
    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = t.add_run(data.get("title", "Security Assessment Report"))
    r.bold = True
    r.font.size = Pt(28)
    r.font.color.rgb = INK
    sub = doc.add_paragraph()
    r = sub.add_run(data.get("subtitle", "Albert Lee Wealth Planning website"))
    r.font.size = Pt(14)
    r.font.color.rgb = MUTED

    meta = doc.add_table(rows=0, cols=2)
    meta.style = "Table Grid"
    for k, v in [
        ("Target", data.get("target", "")),
        ("Scan date", data.get("scan_date", "")),
        ("Prepared by", data.get("prepared_by", "security-scanner agent (Claude Code, Haiku)")),
        ("Files scanned", str(data.get("files_scanned", ""))),
        ("Overall risk rating", rating),
        ("Classification", "Confidential: internal use"),
    ]:
        row = meta.add_row().cells
        cell_text(row[0], k, bold=True)
        if k == "Overall risk rating":
            sev_cell(row[1], v)
        else:
            cell_text(row[1], v)
    widths(meta, [5, 11.6])

    # ---- 1. Executive summary ----
    doc.add_heading("1. Executive summary", level=1)
    summary = data.get("executive_summary") or (
        f"The scan found {len(findings)} issue(s): "
        + ", ".join(f"{counts[s]} {s}" for s in SEVERITIES if counts[s])
        + f". {len(passed)} security checks passed. The overall risk rating is {rating}."
    )
    for para in summary.split("\n\n"):
        doc.add_paragraph(para)

    tbl = doc.add_table(rows=2, cols=len(SEVERITIES))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, s in enumerate(SEVERITIES):
        sev_cell(tbl.rows[0].cells[i], s)
        cell_text(tbl.rows[1].cells[i], counts[s], bold=True, size=16)
        tbl.rows[1].cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        tbl.rows[0].cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER

    top = [f for f in findings if f["severity"] in ("Critical", "High", "Medium")]
    if top:
        doc.add_paragraph()
        p = doc.add_paragraph()
        p.add_run("Priority actions").bold = True
        for f in top:
            doc.add_paragraph(f"[{f['severity']}] {f['title']}: {f['recommendation']}", style="List Number")

    # ---- 2. Scope and methodology ----
    doc.add_heading("2. Scope and methodology", level=1)
    doc.add_heading("Scope", level=2)
    bullets(doc, data.get("scope") or DEFAULT_SCOPE)
    doc.add_heading("Methodology", level=2)
    bullets(doc, data.get("methodology") or DEFAULT_METHOD)

    # ---- 3. Findings summary ----
    doc.add_heading("3. Findings summary", level=1)
    if findings:
        ft = doc.add_table(rows=1, cols=4)
        ft.style = "Table Grid"
        header_row(ft, ["ID", "Finding", "Severity", "Category"])
        for f in findings:
            row = ft.add_row().cells
            cell_text(row[0], f["id"], bold=True)
            cell_text(row[1], f["title"])
            sev_cell(row[2], f["severity"])
            cell_text(row[3], f.get("category", ""))
        widths(ft, [2, 8.6, 2.4, 3.6])
    else:
        doc.add_paragraph("No issues were found.")

    # ---- 4. Detailed findings ----
    doc.add_heading("4. Detailed findings", level=1)
    for f in findings:
        doc.add_heading(f"{f['id']}  {f['title']}", level=2)
        dt_ = doc.add_table(rows=0, cols=2)
        dt_.style = "Table Grid"
        for k in ["Severity", "Category", "Location", "Evidence", "Impact", "Recommendation", "Source"]:
            val = f.get(k.lower(), "")
            if k == "Source":
                val = "Manual review" if val == "manual" else "Automated scan"
            row = dt_.add_row().cells
            shade(row[0], "F3F1EC")
            cell_text(row[0], k, bold=True)
            if k == "Severity":
                sev_cell(row[1], val)
            else:
                cell_text(row[1], val)
        widths(dt_, [3.4, 13.2])
        doc.add_paragraph()

    # ---- 5. Passed checks ----
    doc.add_heading("5. Controls in place (passed checks)", level=1)
    if passed:
        pt = doc.add_table(rows=1, cols=2)
        pt.style = "Table Grid"
        header_row(pt, ["Check", "Detail"])
        for c in passed:
            row = pt.add_row().cells
            cell_text(row[0], "✓ " + c["check"], bold=True, color="17765C")
            cell_text(row[1], c.get("detail", ""))
        widths(pt, [6, 10.6])

    # ---- 6. Limitations ----
    doc.add_heading("6. Limitations", level=1)
    bullets(doc, data.get("limitations") or DEFAULT_LIMITS)

    # ---- Appendix ----
    doc.add_heading("Appendix A. Severity ratings", level=1)
    at = doc.add_table(rows=1, cols=2)
    at.style = "Table Grid"
    header_row(at, ["Rating", "Meaning"])
    for s, meaning in [
        ("Critical", "Actively exploitable now with serious impact (e.g. leaked credentials). Fix immediately."),
        ("High", "Likely to be exploited or exposes personal data. Fix before the next release."),
        ("Medium", "Weakens defences or compliance; exploitation needs another flaw. Fix within 30 days."),
        ("Low", "Hardening or best-practice gap with limited impact. Plan a fix."),
        ("Info", "Observation or operational issue with no direct security impact."),
    ]:
        row = at.add_row().cells
        sev_cell(row[0], s)
        cell_text(row[1], meaning)
    widths(at, [3, 13.6])

    doc.save(sys.argv[2])
    print(f"Saved {sys.argv[2]} ({len(findings)} findings, {len(passed)} passed checks, overall {rating})")


if __name__ == "__main__":
    main()
