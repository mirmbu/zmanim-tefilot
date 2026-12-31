"""בדיקות עם נתונים מדומים (בלי חיבור ל-Hebcal). הרצה: python test_logic.py"""
import os
import tempfile

os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db"))

from datetime import date, time, timedelta
from io import BytesIO

from openpyxl import load_workbook

from builder import build_schedule
from fakes import FakeProvider
from hebrew import format_hdate, hebrew_numeral, hebrew_year_label


def test_hebrew():
    """בודק המרות לעברית: גימטריה, שנה עברית ותאריך עברי."""
    assert hebrew_numeral(15) == "ט״ו"
    assert hebrew_numeral(16) == "ט״ז"
    assert hebrew_numeral(5) == "ה׳"
    assert hebrew_numeral(29) == "כ״ט"
    assert hebrew_year_label(5787) == "תשפ״ז"
    assert format_hdate("5 Cheshvan 5787") == "ה׳ בחשון תשפ״ז"
    assert format_hdate("15 Adar II 5784") == "ט״ו באדר ב׳ תשפ״ד"
    assert format_hdate("2 Sh'vat 5787") == "ב׳ בשבט תשפ״ז"


def test_schedule():
    """בודק את חישוב הלו"ז לייצוא: שורות ריקות לחג, עיגול כלפי מטה, ושימוש ביום שישי למעריב ליל שבת."""
    prayers = [
        {"type": "shacharit", "anchor": "netz", "name": "נץ", "before": 10, "after": 0},
        {"type": "mincha", "anchor": "sunset", "name": "מנחה", "before": 40, "after": 0},
        {"type": "friday_night", "anchor": "plag", "name": "קבלת שבת", "before": 0, "after": 0},
        {"type": "motzash", "anchor": "tzeit85", "name": "מוצש", "before": 0, "after": 3},
    ]
    city, specs, rows = build_schedule(281184, 5787, prayers, FakeProvider())

    # השבת הראשונה (ראש השנה) ושבת ללא פרשה - שורות ריקות
    assert rows[0]["date"] == date(2026, 9, 12) and rows[0]["parasha"] is None
    blank = [r for r in rows if r["parasha"] is None]
    assert {r["date"] for r in blank} == {date(2026, 9, 12), date(2026, 10, 10)}

    first = rows[1]  # 2026-09-19
    assert first["parasha"] == "בראשית"
    assert first["hdate"] == "ה׳ בחשון תשפ״ז"
    # נץ 06:12:10 פחות 10 = 06:02:10 -> 06:00
    assert first["times"][0] == time(6, 0)
    # שקיעה 17:43:27 פחות 40 = 17:03:27 -> 17:00
    assert first["times"][1] == time(17, 0)
    # ליל שבת: לוקחים את יום שישי (18), לא את השבת: 16:18 -> 16:15
    assert first["times"][2] == time(16, 15)
    # 18:10:05 + 3 = 18:13:05 -> 18:10
    assert first["times"][3] == time(18, 10)
    assert len(rows) == 55  # 12.9.2026 עד 1.10.2027 = 55 שבתות



if __name__ == "__main__":
    test_hebrew()
    test_schedule()
    print("כל הבדיקות עברו")
