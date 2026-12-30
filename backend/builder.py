"""הלוגיקה: מחשבת לכל שבת בשנה את שעות התפילות."""
from datetime import date, datetime, time, timedelta

from catalog import ROUND_MINUTES, get_anchor, get_prayer
from cities import get_city
from hebrew import format_hdate


class ScheduleError(ValueError):
    """שגיאה בבקשת הייצוא (נתון לא תקין או חסר). ההודעה מוצגת למשתמש כמו שהיא."""
    pass


def resolve_specs(prayers):
    """בודקת את הבקשה מהפרונט ומחזירה רשימת הגדרות מוכנות לחישוב."""
    if not prayers:
        raise ScheduleError("צריך להגדיר לפחות תפילה אחת")
    specs = []
    for p in prayers:
        prayer = get_prayer(p["type"])
        if not prayer:
            raise ScheduleError(f"תפילה לא מוכרת: {p['type']}")
        anchor = get_anchor(prayer, p["anchor"])
        if not anchor:
            raise ScheduleError(f"נקודת ייחוס לא מתאימה לתפילה {prayer['name']}")
        before = int(p.get("before") or 0)
        after = int(p.get("after") or 0)
        specs.append(
            {
                "name": (p.get("name") or "").strip() or prayer["name"],
                "prayer": prayer,
                "anchor": anchor,
                "before": before,
                "after": after,
                "offset": after - before,  # בדקות; שלילי = לפני
            }
        )
    return specs


def _year_bounds(items):
    """מחזיר (תאריך ראשון, תאריך אחרון) של השנה העברית לפי אירועי הלוח של Hebcal.
    בודק שאורך השנה סביר (340-390 ימים) כדי לא לייצר קובץ שגוי בשקט.
    """
    dates = [date.fromisoformat(it["date"][:10]) for it in items if it.get("date")]
    if not dates:
        raise ScheduleError("Hebcal לא החזיר נתונים לשנה שנבחרה")
    start, end = min(dates), max(dates)
    if not 340 <= (end - start).days <= 390:
        raise ScheduleError(
            f"טווח השנה שהתקבל מ-Hebcal נראה לא תקין ({start} עד {end})"
        )
    return start, end


def _calc_time(zmanim, field, day, offset_minutes):
    """מחשבת שעת תפילה אחת: לוקחת את זמן היום (field) מנתוני Hebcal לתאריך נתון, מוסיפה או מורידה
    דקות (offset_minutes), ומעגלת כלפי מטה ל-ROUND_MINUTES (catalog.py). מחזירה אובייקט time.
    """
    iso = zmanim.get(field, {}).get(day.isoformat())
    if not iso:
        raise ScheduleError(f"חסר זמן '{field}' לתאריך {day} בנתונים מ-Hebcal")
    dt = datetime.fromisoformat(iso) + timedelta(minutes=offset_minutes)
    minute = dt.minute - (dt.minute % ROUND_MINUTES)  # עיגול כלפי מטה
    return time(dt.hour, minute)


def build_schedule(geonameid, hebrew_year, prayers, provider):
    """הלוגיקה המרכזית של הייצוא לאקסל.
    לכל שבת בשנה העברית (מהראשונה עד האחרונה) מחשבת את שעות כל התפילות שהוגדרו.
    שבת בלי פרשה (חג) יוצאת שורה ריקה. מעגלת כלפי מטה.
    מחזירה (עיר, הגדרות התפילות, שורות).
    """
    city = get_city(geonameid)
    if not city:
        raise ScheduleError("עיר לא מוכרת")
    specs = resolve_specs(prayers)

    items = provider.get_calendar(hebrew_year)
    start, end = _year_bounds(items)

    parasha_by_date = {}
    for it in items:
        if it.get("category") == "parashat":
            parasha_by_date[it["date"][:10]] = it

    # יום לפני תחילת השנה נדרש בשביל ליל שבת
    zmanim = provider.get_zmanim(city["geonameid"], start - timedelta(days=1), end)

    rows = []
    day = start + timedelta(days=(5 - start.weekday()) % 7)  # השבת הראשונה (שבת = 5)
    while day <= end:
        parasha = parasha_by_date.get(day.isoformat())
        if parasha is None:
            # שבת שיש בה חג (אין פרשה) - שורה ריקה
            rows.append({"date": day, "parasha": None, "hdate": None, "times": [None] * len(specs)})
        else:
            name = parasha.get("hebrew") or parasha.get("title", "")
            name = name.replace("פרשת ", "", 1).strip()
            times = []
            for s in specs:
                base_day = day + timedelta(days=s["prayer"]["day_offset"])
                times.append(_calc_time(zmanim, s["anchor"]["field"], base_day, s["offset"]))
            rows.append(
                {
                    "date": day,
                    "parasha": name,
                    "hdate": format_hdate(parasha.get("hdate", "")),
                    "times": times,
                }
            )
        day += timedelta(days=7)

    return city, specs, rows
