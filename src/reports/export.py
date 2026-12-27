"""Excel and PDF downloads (aggregated, no candidate numbers)."""
from io import BytesIO
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table

def excel_report(sheets):
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for name, df in sheets.items():
            df.to_excel(writer, sheet_name=name, index=False)
    return buf.getvalue()

def _table(df):
    data = [list(df.columns)] + df.astype(str).values.tolist()
    return Table(data, repeatRows=1, style=[("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                 ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("FONTSIZE", (0, 0), (-1, -1), 8)])

def _chart(subjects):
    d = Drawing(750, 230)
    ch = VerticalBarChart()
    ch.x, ch.y, ch.width, ch.height = 40, 70, 690, 140
    ch.data = [subjects.pass_pct.tolist()]
    ch.categoryAxis.categoryNames = subjects.subject.tolist()
    ch.categoryAxis.labels.angle = 45
    ch.categoryAxis.labels.boxAnchor = "ne"
    ch.categoryAxis.labels.fontSize = 7
    ch.valueAxis.valueMin, ch.valueAxis.valueMax = 0, 100
    d.add(ch)
    return d

def pdf_report(school, year, gpa, over, divs, subjects, gender):
    styles = getSampleStyleSheet()
    P = lambda text, style="BodyText": Paragraph(escape(text), styles[style])
    best, weak = subjects.iloc[0], subjects.iloc[-1]
    story = [P(school, "Title"), P(f"CSEE {year} performance report"),
             P("Executive summary", "Heading2"),
             P(f"{over['Registered']} registered, {over['With a division']} with a division, "
               f"{over['Absent']} absent. Pass rate (divisions I-IV): {over['Pass rate %']}%. "
               f"NECTA centre GPA: {gpa}."),
             P("Overall performance", "Heading2"), _table(divs),
             P("Subject analysis (pass rate %)", "Heading2"), _chart(subjects), _table(subjects),
             P("Gender analysis", "Heading2")]
    story.append(_table(gender.astype(object)) if not gender.empty else
                 P("No comparison: no subject has both girls and boys."))
    story += [P("Key findings and recommendations", "Heading2"),
              P(f"Highest pass rate: {best.subject} ({best.pass_pct}%, n={best.n}). "
                f"Lowest: {weak.subject} ({weak.pass_pct}%, n={weak.n})."),
              P(f"Recommendation: review learning support in {weak.subject} first. "
                "These figures describe results; they do not explain their causes."),
              Spacer(1, 12), P("Source: NECTA. This report is not affiliated with NECTA.")]
    buf = BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4)).build(story)
    return buf.getvalue()
