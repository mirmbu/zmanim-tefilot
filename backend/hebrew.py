"""המרות לעברית: גימטריה, שמות חודשים, תאריך עברי."""
import re

_ONES = ["", "א", "ב", "ג", "ד", "ה", "ו", "ז", "ח", "ט"]
_TENS = ["", "י", "כ", "ל", "מ", "נ", "ס", "ע", "פ", "צ"]
_HUNDREDS = ["", "ק", "ר", "ש"]

# Hebcal כותב חודשים באנגלית (תעתיק). מנרמלים: אותיות קטנות, בלי גרש.
_MONTHS = {
    "nisan": "ניסן",
    "iyyar": "אייר",
    "iyar": "אייר",
    "sivan": "סיון",
    "tamuz": "תמוז",
    "tammuz": "תמוז",
    "av": "אב",
    "elul": "אלול",
    "tishrei": "תשרי",
    "cheshvan": "חשון",
    "kislev": "כסלו",
    "tevet": "טבת",
    "shvat": "שבט",
    "adar": "אדר",
    "adar i": "אדר א׳",
    "adar ii": "אדר ב׳",
}


def _letters(n):
    """ממירה מספר לאותיות עבריות (גימטריה) בלי גרש/גרשיים: 787 הופך ל"תשפז"."""
    s = ""
    while n >= 400:
        s += "ת"
        n -= 400
    s += _HUNDREDS[n // 100]
    n %= 100
    if n == 15:
        return s + "טו"
    if n == 16:
        return s + "טז"
    return s + _TENS[n // 10] + _ONES[n % 10]


def hebrew_numeral(n):
    """מספר באותיות עבריות, עם גרש/גרשיים: 15 -> ט״ו, 5 -> ה׳."""
    letters = _letters(n)
    if len(letters) == 1:
        return letters + "׳"
    return letters[:-1] + "״" + letters[-1]


def hebrew_year_label(year):
    """5787 -> תשפ״ז (בלי האלפים)."""
    return hebrew_numeral(year % 1000)


def format_hdate(hdate):
    """'5 Cheshvan 5787' -> 'ה׳ בחשון תשפ״ז'"""
    m = re.match(r"^\s*(\d+)\s+(.+?)\s+(\d+)\s*$", hdate or "")
    if not m:
        return hdate or ""
    day, month, year = int(m.group(1)), m.group(2), int(m.group(3))
    key = month.lower().replace("'", "").replace("’", "").strip()
    month_he = _MONTHS.get(key, month)
    return f"{hebrew_numeral(day)} ב{month_he} {hebrew_year_label(year)}"
