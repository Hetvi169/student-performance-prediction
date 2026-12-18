"""Turn a 'report' dict into PDF bytes or CSV text. Pure functions (no database).

report = {"title": str, "subtitle": str, "meta": [(label, value)],
          "tables": [{"heading": str, "headers": [..], "rows": [[..], ..]}], "note": str}
"""
import csv
import io
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ESTIMATE_NOTE = ("Predicted marks are machine-learning ESTIMATES based on past data. They are not "
                 "guaranteed examination results and should be used only as a study aid.")


def _fmt(v):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.1f}"
    return str(v)


def render_pdf(report) -> bytes:
    wide = any(len(t["headers"]) > 6 for t in report["tables"])
    page = landscape(A4) if wide else A4
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=page, leftMargin=15 * mm, rightMargin=15 * mm,
                            topMargin=15 * mm, bottomMargin=15 * mm, title=report["title"])
    styles = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=styles["BodyText"], fontSize=8, leading=10)
    head = ParagraphStyle("head", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")
    story = [Paragraph(escape(report["title"]), styles["Title"])]
    if report.get("subtitle"):
        story.append(Paragraph(escape(report["subtitle"]), styles["Heading3"]))
    for label, value in report.get("meta", []):
        story.append(Paragraph(f"<b>{escape(str(label))}:</b> {escape(_fmt(value))}", styles["BodyText"]))
    story.append(Paragraph(f"Generated on {datetime.now():%d %b %Y, %H:%M}", styles["BodyText"]))
    story.append(Spacer(1, 6 * mm))

    usable = page[0] - 30 * mm
    for t in report["tables"]:
        story.append(Paragraph(escape(t["heading"]), styles["Heading2"]))
        if not t["rows"]:
            story.append(Paragraph("No data available.", styles["BodyText"]))
            story.append(Spacer(1, 4 * mm))
            continue
        data = [[Paragraph(escape(str(h)), head) for h in t["headers"]]]
        for row in t["rows"]:
            data.append([Paragraph(escape(_fmt(c)), cell) for c in row])
        table = Table(data, colWidths=[usable / len(t["headers"])] * len(t["headers"]), repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2c3e82")),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b8bfd8")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f4fb")]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story += [table, Spacer(1, 6 * mm)]
    story.append(Paragraph("<i>" + escape(report.get("note") or ESTIMATE_NOTE) + "</i>", styles["BodyText"]))
    doc.build(story)
    return buf.getvalue()


def render_csv(report) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow([report["title"]])
    for label, value in report.get("meta", []):
        w.writerow([label, _fmt(value)])
    for t in report["tables"]:
        w.writerow([])
        w.writerow([t["heading"]])
        w.writerow(t["headers"])
        for row in t["rows"]:
            w.writerow(["" if c is None else c for c in row])
    w.writerow([])
    w.writerow([report.get("note") or ESTIMATE_NOTE])
    return out.getvalue()
