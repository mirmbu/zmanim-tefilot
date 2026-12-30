"""יצירת קובץ האקסל."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from catalog import ROUND_MINUTES
from hebrew import hebrew_year_label


def to_xlsx_bytes(city, hebrew_year, specs, rows):
    """בונה את קובץ האקסל ומחזירה אותו כ-bytes.
    גיליון 1: שורה לכל שבת (פרשה, תאריך עברי, עמודה לכל תפילה בפורמט שעה) + הערת עיגול וקרדיט ל-Hebcal.
    גיליון 2 ("הגדרות"): איך חושבה כל עמודה. שבת עם חג נשארת שורה ריקה.
    לשינוי עיצוב (צבעים, רוחב עמודות) - לערוך כאן.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = f"זמני תפילות {hebrew_year_label(hebrew_year)}"
    ws.sheet_view.rightToLeft = True

    header_font = Font(bold=True)
    header_fill = PatternFill("solid", fgColor="DDE7F3")
    center = Alignment(horizontal="center", vertical="center")

    headers = ["פרשה", "תאריך עברי"] + [s["name"] for s in specs]
    for col, text in enumerate(headers, start=1):
        c = ws.cell(row=1, column=col, value=text)
        c.font, c.fill, c.alignment = header_font, header_fill, center

    for r, row in enumerate(rows, start=2):
        if row["parasha"] is None:
            continue  # שבת עם חג - שורה ריקה
        ws.cell(row=r, column=1, value=row["parasha"])
        ws.cell(row=r, column=2, value=row["hdate"])
        for i, t in enumerate(row["times"], start=3):
            c = ws.cell(row=r, column=i, value=t)
            c.number_format = "hh:mm"
            c.alignment = center

    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 20
    for col in range(3, len(headers) + 1):
        ws.column_dimensions[get_column_letter(col)].width = max(14, len(headers[col - 1]) + 4)
    ws.freeze_panes = "C2"

    note_row = len(rows) + 3
    ws.cell(row=note_row, column=1, value=f"{city['name']} | זמנים מעוגלים כלפי מטה לכל {ROUND_MINUTES} דקות")
    ws.cell(row=note_row + 1, column=1, value="הזמנים מחושבים באמצעות Hebcal.com (CC BY 4.0)")

    # גיליון הגדרות - כדי שיהיה ברור איך חושבה כל עמודה
    ds = wb.create_sheet("הגדרות")
    ds.sheet_view.rightToLeft = True
    for col, text in enumerate(["עמודה", "תפילה", "נקודת ייחוס", "לפני (דקות)", "אחרי (דקות)"], start=1):
        c = ds.cell(row=1, column=col, value=text)
        c.font, c.fill = header_font, header_fill
    for r, s in enumerate(specs, start=2):
        ds.cell(row=r, column=1, value=s["name"])
        ds.cell(row=r, column=2, value=s["prayer"]["name"])
        ds.cell(row=r, column=3, value=s["anchor"]["label"])
        ds.cell(row=r, column=4, value=s["before"])
        ds.cell(row=r, column=5, value=s["after"])
    for col in range(1, 6):
        ds.column_dimensions[get_column_letter(col)].width = 24

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
