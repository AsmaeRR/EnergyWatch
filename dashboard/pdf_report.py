from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _fmt(v):
    if isinstance(v, float):
        return f"{v:,.3f}".rstrip("0").rstrip(".") if abs(v) < 100 else f"{v:,.1f}"
    return "" if v is None else str(v)


def build_pdf(title, df, author, scope, summary=None):
    """Retourne les octets d'un rapport PDF (A4 paysage) à partir d'un DataFrame."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=title)
    ss = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=ss["BodyText"], fontSize=7.5, leading=9)
    head = ParagraphStyle("head", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")

    story = [Paragraph("Energy Watch", ss["Title"]), Paragraph(title, ss["Heading2"]),
             Paragraph(f"Périmètre : {scope} &nbsp;|&nbsp; Généré par : {author} &nbsp;|&nbsp; "
                       f"Date : {datetime.now():%d/%m/%Y %H:%M}", ss["Normal"]), Spacer(1, 0.3 * cm)]
    for line in summary or []:
        story.append(Paragraph(f"• {line}", ss["Normal"]))
    story.append(Spacer(1, 0.4 * cm))

    data = [[Paragraph(str(c), head) for c in df.columns]]
    for row in df.itertuples(index=False):
        data.append([Paragraph(_fmt(v), cell) for v in row])
    width = landscape(A4)[0] - 3 * cm
    table = Table(data, colWidths=[width / len(df.columns)] * len(df.columns), repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f4e79")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#b0b8c0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(table)

    def footer(canvas, d):
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 0.8 * cm, f"Page {d.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def build_sections_pdf(title, sections, author, scope, summary=None):
    """sections : liste de (titre, DataFrame). Rapport PDF A4 paysage multi-sections."""
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm, title=title)
    ss = getSampleStyleSheet()
    cell = ParagraphStyle("cell", parent=ss["BodyText"], fontSize=7.5, leading=9)
    head = ParagraphStyle("head", parent=cell, textColor=colors.white, fontName="Helvetica-Bold")
    story = [Paragraph("Energy Watch", ss["Title"]), Paragraph(title, ss["Heading2"]),
             Paragraph(f"{scope} &nbsp;|&nbsp; {author} &nbsp;|&nbsp; {datetime.now():%d/%m/%Y %H:%M}", ss["Normal"]), Spacer(1, 0.3 * cm)]
    for line in summary or []:
        story.append(Paragraph(f"• {line}", ss["Normal"]))
    width = landscape(A4)[0] - 3 * cm
    for name, df in sections:
        story += [Spacer(1, 0.4 * cm), Paragraph(name, ss["Heading3"])]
        if df is None or df.empty:
            story.append(Paragraph("-", ss["Normal"]))
            continue
        data = [[Paragraph(str(c), head) for c in df.columns]] + [[Paragraph(_fmt(v), cell) for v in row] for row in df.itertuples(index=False)]
        table = Table(data, colWidths=[width / len(df.columns)] * len(df.columns), repeatRows=1)
        table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0E9F6E")),
                                   ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EEF6F2")]),
                                   ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#B0B8C0")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story.append(table)
    doc.build(story)
    return buf.getvalue()
