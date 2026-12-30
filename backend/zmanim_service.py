"""זמני היום לתאריך בודד, בעזרת חלון חודשי (בקשה אחת לחודש, נשמרת בזיכרון ובדיסק)."""
import calendar
from datetime import date, datetime, timedelta

import providers

# מטמון בזיכרון של חודשים שכבר נטענו.
_mem = {}


def _month_raw(geonameid, year, month):
    """מחזירה את זמני היום הגולמיים של חודש שלם לעיר, בבקשה אחת (נשמר בזיכרון ובדיסק).
    שימוש בחלון חודשי חוסך בקשות: כל ימי החודש מגיעים יחד.
    """
    key = (id(providers.provider), geonameid, year, month)
    if key not in _mem:
        if len(_mem) > 60:
            _mem.clear()
        start = date(year, month, 1)
        end = date(year, month, calendar.monthrange(year, month)[1])
        _mem[key] = providers.provider.get_zmanim(geonameid, start, end)
    return _mem[key]


def _add_derived(out):
    """מוסיפה ל-out זמנים שמחושבים מהזמנים של Hebcal (Hebcal עצמו לא נותן אותם).
    כרגע: "שעה עשירית" = תחילת השעה העשירית = 9 שעות זמניות מלאות מתחילת היום.
    שעה זמנית = חלק מ-12 של היום, ושיטות שונות מגדירות אחרת את תחילת היום וסופו:
      shaaAsiritGRA     - גר"א: מהנץ עד השקיעה.
      shaaAsiritMGA72   - מג"א: מ-72 דקות לפני הנץ עד צאת הכוכבים ב-72 דקות.
      shaaAsiritMGA161  - מג"א: מעלות השחר (16.1 מעלות) עד צאת הכוכבים באותה זווית.
                          צאת הכוכבים ב-16.1 מעלות לא ניתנת ע"י Hebcal, ולכן היא מחושבת בסימטריה:
                          שקיעה + (נץ פחות עלות השחר). הסטייה קטנה משניות ספורות.
    כדי להסיר שיטה: למחוק את החישוב כאן ואת השורה ב-anchors.py (ZMAN_ROWS ו-ANCHORS).
    שיטה שחסרים לה נתונים מדולגת בשקט."""
    sunrise, sunset = out.get("sunrise"), out.get("sunset")
    if not (sunrise and sunset):
        return

    def ninth_hour(start, end):
        return start + (end - start) * 9 / 12  # 9 שעות זמניות מלאות = 9/12 מהיום

    out["shaaAsiritGRA"] = ninth_hour(sunrise, sunset)
    out["shaaAsiritMGA72"] = ninth_hour(
        sunrise - timedelta(minutes=72), out.get("tzeit72min") or sunset + timedelta(minutes=72)
    )
    alot = out.get("alotHaShachar")
    if alot:
        out["shaaAsiritMGA161"] = ninth_hour(alot, sunset + (sunrise - alot))


def day_times(geonameid, d):
    """{שם_שדה: datetime מודע-אזור-זמן} לתאריך d."""
    raw = _month_raw(geonameid, d.year, d.month)
    iso = d.isoformat()
    out = {}
    for field, values in raw.items():
        if isinstance(values, dict) and iso in values:
            try:
                out[field] = datetime.fromisoformat(values[iso])
            except ValueError:
                pass
    if not out:
        raise ValueError(f"אין נתוני זמנים לתאריך {iso}")
    _add_derived(out)
    return out
