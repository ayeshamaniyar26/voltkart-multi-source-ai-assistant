"""Serialize complete, persisted SQL results to an Excel workbook."""

from io import BytesIO
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def append_values(sheet, values):
    sheet.append(values)
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            # Uploaded text stays literal in spreadsheet applications.
            cell.data_type = "s"


def format_table(sheet):
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.sheet_view.showGridLines = False
    for cell in sheet[1]:
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="17365D")
    for column in sheet.columns:
        width = max(len(str(cell.value or "")) for cell in column)
        sheet.column_dimensions[get_column_letter(column[0].column)].width = min(78, max(14, width + 3))


def result_workbook(turns):
    workbook = Workbook()
    evidence = workbook.active
    evidence.title = "Sources and SQL"
    append_values(evidence, ["Worksheet", "Question", "Timestamp (UTC)", "Source tables", "Business definitions", "SQL"])
    for index, turn in enumerate(turns, 1):
        answer = turn["answer"]
        if (not answer.get("sql") or not answer.get("columns") or not answer.get("rows")
                or answer.get("truncated") or answer.get("failed")):
            continue
        label = re.sub(r'[\\/*?:\[\]]', '', " ".join(turn["prompt"].split()))
        label = label.strip(" '")[:24].rstrip(" '") or "Results"
        sheet = workbook.create_sheet(f"{index} {label}"[:31].rstrip("'"))
        append_values(sheet, answer["columns"])
        for row in answer["rows"]:
            append_values(sheet, row)
        format_table(sheet)
        append_values(evidence, [sheet.title, turn["prompt"], turn["created_at"],
                                 ", ".join(answer.get("sources") or []),
                                 ", ".join(answer.get("dictionaries") or []), answer["sql"]])
        for cell in evidence[evidence.max_row]:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
    if len(workbook.worksheets) == 1:
        return None
    format_table(evidence)
    workbook.active = 1
    stream = BytesIO()
    workbook.save(stream)
    return stream.getvalue()
