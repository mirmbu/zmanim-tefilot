"""תאריכים עבריים וכללי סינון (ימי שבוע, טווח תאריכים, ראש חודש).

כל החישובים כאן מקומיים (pyluach), ללא פנייה לאינטרנט.
מספור חודשים: ניסן=1 ... אלול=6, תשרי=7 ... שבט=11, אדר=12 (בשנה מעוברת אדר א׳), אדר ב׳=13.
"""
from pyluach import dates

from hebrew import hebrew_numeral, hebrew_year_label

# מיקום החודש בתוך שנה עברית (שנה מתחילה בתשרי)
_POS = {7: 0, 8: 1, 9: 2, 10: 3, 11: 4, 12: 5, 13: 6, 1: 7, 2: 8, 3: 9, 4: 10, 5: 11, 6: 12}

def is_leap(year):
    """שנה עברית מעוברת (מחזור 19 שנים)."""
    return (7 * year + 1) % 19 < 7


WEEKDAYS_HE = ["ראשון", "שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת"]


def heb_dow(d):
    """0 = ראשון ... 6 = שבת."""
    return (d.weekday() + 1) % 7


def hebrew_parts(d):
    """מחזירה (שנה, חודש, יום) עבריים של תאריך לועזי, בעזרת pyluach."""
    h = dates.HebrewDate.from_pydate(d)
    return h.year, h.month, h.day


def month_name(month, leap):
    """שם החודש העברי לפי מספרו. בשנה מעוברת חודש 12 נקרא "אדר א׳"."""
    names = {1: "ניסן", 2: "אייר", 3: "סיון", 4: "תמוז", 5: "אב", 6: "אלול", 7: "תשרי",
             8: "חשון", 9: "כסלו", 10: "טבת", 11: "שבט", 12: "אדר", 13: "אדר ב׳"}
    if month == 12 and leap:
        return "אדר א׳"
    return names[month]


def hebrew_date_label(d):
    """'ד׳ בטבת תשפ״ז'"""
    year, month, day = hebrew_parts(d)
    return f"{hebrew_numeral(day)} ב{month_name(month, is_leap(year))} {hebrew_year_label(year)}"


def is_rosh_chodesh(d):
    """האם התאריך ראש חודש: היום ה-30 בחודש, או היום ה-1 (חוץ מתשרי, שהוא ראש השנה)."""
    _, month, day = hebrew_parts(d)
    return day == 30 or (day == 1 and month != 7)


def _in_range(d, m_from, d_from, m_to, d_to):
    """האם התאריך בתוך טווח תאריכים עבריים (חודש+יום "מ" עד "עד").
    תומכת בטווח שעובר את ראש השנה (למשל מניסן עד תשרי). אם הטווח ריק - מחזירה True.
    "אדר ב׳" בשנה רגילה נחשב לאדר.
    """
    if None in (m_from, d_from, m_to, d_to):
        return True
    year, month, day = hebrew_parts(d)
    leap = is_leap(year)
    fix = lambda m: 12 if (m == 13 and not leap) else m  # אדר ב׳ בשנה רגילה = אדר
    start = (_POS[fix(m_from)], d_from)
    end = (_POS[fix(m_to)], d_to)
    key = (_POS[month], day)
    if start <= end:
        return start <= key <= end
    return key >= start or key <= end  # טווח שעובר את ראש השנה


def matches(rule, d):
    """האם כלל (PrayerTime / Tosafa) חל בתאריך d."""
    if rule.weekdays:
        allowed = {int(x) for x in rule.weekdays.split(",") if x.strip() != ""}
        if allowed and heb_dow(d) not in allowed:
            return False
    if not _in_range(d, rule.month_from, rule.day_from, rule.month_to, rule.day_to):
        return False
    rc = is_rosh_chodesh(d)
    if rule.rosh_chodesh == "only" and not rc:
        return False
    if rule.rosh_chodesh == "exclude" and rc:
        return False
    return True
