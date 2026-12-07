from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def conversation_pdf(turns):
    output = BytesIO()
    styles = getSampleStyleSheet()
    blocks = [Paragraph("VoltKart conversation", styles["Title"])]
    def paragraph(text, style="BodyText"):
        normalized = str(text).translate({0x2010: "-", 0x2011: "-", 0x202F: " ", 0x2009: " ", 0x2212: "-"})
        blocks.append(Paragraph(escape(normalized).replace("\n", "<br/>"), styles[style]))
    for turn in turns:
        answer = turn["answer"]
        paragraph(f"User · {turn['created_at']} UTC", "Heading3")
        paragraph(turn["prompt"])
        paragraph(f"VoltKart · {turn['created_at']} UTC", "Heading3")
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
