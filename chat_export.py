from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Circle, Drawing, Line, Rect, String, Wedge
from reportlab.lib.colors import HexColor

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


CHART_COLORS = ["#6242a4", "#398384", "#b96f75", "#a8792c", "#7461bd", "#48749c"]


def chart_drawing(chart):
    drawing = Drawing(420, 190)
    points = chart["points"]
    labels, values = zip(*points)
    if chart["kind"] == "pie":
        total = sum(values)
        angle = 0
        for index, value in enumerate(values):
            end = angle + 360 * value / total
            if value:
                drawing.add(Wedge(202, 94, 80, angle, end, fillColor=HexColor(CHART_COLORS[index % len(CHART_COLORS)]),
                                  strokeColor=None))
            angle = end
        return drawing

    left, bottom, width, height = 48, 44, 356, 125
    low, high = min(0, *values), max(0, *values)
    span = high - low or 1
    step = width / len(values)
    def y(value):
        return bottom + height * (value - low) / span
    for tick in range(5):
        value = low + span * tick / 4
        drawing.add(Line(left, y(value), left + width, y(value), strokeColor=HexColor("#ded4eb")))
        drawing.add(String(left - 4, y(value), f"{value:,.3g}", textAnchor="end", fontSize=7))
    accent = HexColor(CHART_COLORS[0])
    interval = max(1, (len(labels) + 6) // 7)
    previous = None
    for index, (label, value) in enumerate(zip(labels, values)):
        x = left + (index + .5) * step
        if chart["kind"] == "bar":
            drawing.add(Rect(x - step * .32, min(y(value), y(0)), step * .64,
                             abs(y(value) - y(0)), fillColor=accent, strokeColor=None))
        else:
            if previous:
                drawing.add(Line(*previous, x, y(value), strokeColor=accent, strokeWidth=2))
            drawing.add(Circle(x, y(value), 2.5, fillColor=accent, strokeColor=None))
        previous = x, y(value)
        if index % interval == 0:
            drawing.add(String(x, 32, label[:12], textAnchor="middle", fontSize=7))
    drawing.add(String(left, 178, chart["y"], fontSize=8))
    drawing.add(String(left, 14, chart["x"], fontSize=8))
    return drawing


def conversation_pdf(turns, *, title=None):
    output = BytesIO()
    styles = getSampleStyleSheet()
    blocks = [Paragraph("VoltKart conversation", styles["Title"])]
    def paragraph(text, style="BodyText"):
        normalized = str(text).translate({0x2010: "-", 0x2011: "-", 0x202F: " ", 0x2009: " ", 0x2212: "-"})
        blocks.append(Paragraph(escape(normalized).replace("\n", "<br/>"), styles[style]))
    if title:
        paragraph(title, "Heading2")
    for turn in turns:
        answer = turn["answer"]
        paragraph(f"User · {turn['created_at']} UTC", "Heading3")
        paragraph(turn["prompt"])
        paragraph(f"VoltKart · {turn['created_at']} UTC", "Heading3")
        if isinstance(answer.get("web_search"), bool):
            paragraph("Web search: " + ("On" if answer["web_search"] else "Off"))
        if answer.get("message"):
            paragraph(answer["message"])
        if answer.get("assumption"):
            paragraph(answer["assumption"])
        columns = answer.get("columns", [])
        if columns:
            paragraph(" | ".join(columns))
            for row in answer["rows"]:
                paragraph(" | ".join("—" if cell is None else str(cell) for cell in row))
        for claim in answer.get("claims", []):
            paragraph(claim["text"])
            paragraph(f"{claim['filename']} · {claim['date'] or 'Date unavailable'} · {claim['location']}")
            paragraph(claim["quote"])
        for claim in answer.get("web_claims", []):
            paragraph(claim["text"])
            paragraph(claim["title"] + " · " + claim["url"])
            paragraph(claim["quote"])
        if answer.get("chart"):
            chart = answer["chart"]
            paragraph(chart["title"], "Heading3")
            blocks.append(chart_drawing(chart))
            if chart["kind"] == "pie":
                for index, (label, value) in enumerate(chart["points"]):
                    hue = CHART_COLORS[index % len(CHART_COLORS)]
                    blocks.append(Paragraph(f'<font color="{hue}">●</font> ' + escape(f"{label} · {value}"), styles["BodyText"]))
        if answer.get("sources"):
            paragraph("Tables: " + ", ".join(answer["sources"]))
            paragraph(answer["sql"])
        for computation in answer.get("computations", []):
            paragraph("Tables: " + ", ".join(computation["sources"]))
            paragraph(computation["sql"])
        if answer.get("dictionaries"):
            paragraph("Definitions supplied: " + ", ".join(answer["dictionaries"]))
        blocks.append(Spacer(1, 12))
    SimpleDocTemplate(output, title="VoltKart conversation").build(blocks)
    return output.getvalue()
