"""קריאה ושמירה של הגדרות כלליות (שם בית הכנסת, עיר, צורת הצגת הודעות וכו׳).
להוספת הגדרה: להוסיף ל-DEFAULTS כאן, ל-SettingsIn ב-admin_api.py ולטופס SettingsTab.jsx,
ואז להשתמש בה במקום הרלוונטי (למשל display.py)."""
import json

from models import Setting

# ברירות המחדל של כל ההגדרות. כל ערך כאן ניתן לשינוי בממשק הניהול (לשונית הגדרות).
DEFAULTS = {
    "synagogue_name": "בית המדרש המרכזי - גבעת הפרשה",
    "city_geonameid": 281184,
    "announcement_seconds": 12,
    "announcement_mode": "rotate",   # rotate = מתחלפות / all = כולן יחד
    "show_tomorrow": "after_mincha",  # never / after_mincha / always
    "candle_minutes": 18,             # דקות לפני שקיעה (נקבע לפי מנהג המקום)
    "havdalah_anchor": "tzeit85",
    "havdalah_offset": 0,
}


def get_settings(db):
    """מחזירה את כל ההגדרות: ברירות המחדל (DEFAULTS) מעודכנות בערכים ששמרו בטבלת settings."""
    s = dict(DEFAULTS)
    for row in db.query(Setting).all():
        try:
            s[row.key] = json.loads(row.value)
        except ValueError:
            pass
    return s


def save_settings(db, updates):
    """שומרת הגדרות בטבלה (מוסיפה או מעדכנת). מתעלמת ממפתחות שאינם ב-DEFAULTS."""
    for key, value in updates.items():
        if key not in DEFAULTS:
            continue
        row = db.get(Setting, key)
        if row:
            row.value = json.dumps(value, ensure_ascii=False)
        else:
            db.add(Setting(key=key, value=json.dumps(value, ensure_ascii=False)))
    db.commit()
