"""מקור הנתונים: Hebcal REST API (חינמי, ללא מפתח).

כל הפנייה לאתר חיצוני נמצאת בקובץ הזה בלבד. אם נחליט להחליף מקור
(למשל ספרייה מקומית) - מחליפים רק את המחלקה הזו.
התוצאות נשמרות בתיקיית cache כדי לא לפנות שוב לאתר על אותה שנה ועיר.
"""
import json
import math
import time
from datetime import date, timedelta
from pathlib import Path

try:
    import truststore

    truststore.inject_into_ssl()  # שימוש בתעודות של מערכת ההפעלה (רשתות ארגוניות)
except ImportError:
    pass

import requests

# הכתובת הראשית של ה-API.
BASE_URL = "https://www.hebcal.com"
# תיקיית שמירת התוצאות, כדי לא לפנות שוב לאתר על אותה שנה/חודש.
CACHE_DIR = Path(__file__).parent / "cache"
# מקסימום ימים בבקשת זמנים אחת (המגבלה של Hebcal היא 180).
CHUNK_MAX_DAYS = 170  # ה-API מגביל טווח ל-180 יום


class HebcalError(Exception):
    """שגיאת תקשורת עם Hebcal (אין אינטרנט, האתר לא זמין וכו׳)."""
    pass


class HebcalProvider:
    """ספק הנתונים מ-Hebcal. כל הפניות לאתר חיצוני בפרויקט עוברות דרך המחלקה הזו בלבד.
    להחלפת מקור הנתונים: ליצור מחלקה אחרת עם אותן שלוש פונקציות
    (get_calendar, get_calendar_full, get_zmanim) ולהחליף ב-providers.py.
    """
    def __init__(self, use_cache=True, pause_seconds=0.5):
        """use_cache = שמירת תוצאות בתיקיית cache (מומלץ). pause_seconds = השהיה בין בקשות רצופות, מנימוס לאתר."""
        self.use_cache = use_cache
        self.pause_seconds = pause_seconds
        self._down_until = 0.0

    # ---------- עזרים ----------
    def _get(self, path, params):
        """שולחת בקשת GET ל-Hebcal ומחזירה JSON. מנסה עד 3 פעמים.
        אחרי כישלון מלא היא "נזכרת" שהאתר לא זמין למשך דקה, כדי שמסך התצוגה לא יחכה שוב ושוב.
        """
        if time.time() < self._down_until:
            raise HebcalError("Hebcal אינו זמין כרגע (ננסה שוב בעוד דקה)")
        last_error = None
        for attempt in range(3):
            try:
                resp = requests.get(
                    BASE_URL + path,
                    params=params,
                    timeout=20,
                    headers={"User-Agent": "zmanim-tefilot/0.1"},
                )
                resp.raise_for_status()
                return resp.json()
            except (requests.RequestException, ValueError) as e:
                last_error = e
                time.sleep(1.5 * (attempt + 1))
        self._down_until = time.time() + 60
        raise HebcalError(f"הפנייה ל-Hebcal נכשלה: {last_error}")

    def _cached(self, name, loader):
        """שומרת תוצאה בקובץ בתיקיית cache וקוראת ממנו בפעם הבאה במקום לפנות לאתר.
        לרענון נתונים: למחוק את תיקיית cache.
        """
        path = CACHE_DIR / name
        if self.use_cache and path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                pass  # קובץ פגום - נטען מחדש
        data = loader()
        if self.use_cache:
            CACHE_DIR.mkdir(exist_ok=True)
            path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    # ---------- נתונים ----------
    def get_calendar(self, hebrew_year):
        """רשימת אירועי שנה עברית (פרשות וחגים, לוח ישראל). מחזיר list של items."""

        def load():
            """הפנייה בפועל ל-Hebcal עבור לוח הייצוא."""
            data = self._get(
                "/hebcal",
                {
                    "v": 1,
                    "cfg": "json",
                    "year": hebrew_year,
                    "yt": "H",
                    "s": "on",    # פרשות
                    "maj": "on",  # חגים עיקריים (לקביעת גבולות השנה)
                    "i": "on",    # לוח ישראל
                },
            )
            return data.get("items", [])

        return self._cached(f"calendar_{hebrew_year}.json", load)

    def get_calendar_full(self, hebrew_year):
        """לוח מלא לתצוגה: פרשות, חגים, ראש חודש, תעניות. מחזיר list של items."""

        def load():
            """הפנייה בפועל ל-Hebcal עבור הלוח המלא."""
            data = self._get(
                "/hebcal",
                {
                    "v": 1, "cfg": "json", "year": hebrew_year, "yt": "H",
                    "s": "on", "maj": "on", "min": "on", "mod": "on",
                    "nx": "on", "mf": "on", "i": "on",
                },
            )
            return data.get("items", [])

        return self._cached(f"calendar_full_{hebrew_year}.json", load)

    def get_zmanim(self, geonameid, start, end):
        """זמני היום לטווח תאריכים. מחזיר {שם_זמן: {'YYYY-MM-DD': 'ISO'}}."""

        def load():
            """מחלקת את הטווח לבקשות של עד CHUNK_MAX_DAYS ימים, שולחת אותן ומאחדת את התוצאות
            למבנה {שם_זמן: {תאריך: שעה}}.
            """
            total_days = (end - start).days + 1
            chunks = max(1, math.ceil(total_days / CHUNK_MAX_DAYS))
            size = math.ceil(total_days / chunks)
            merged = {}
            cursor = start
            while cursor <= end:
                chunk_end = min(cursor + timedelta(days=size - 1), end)
                data = self._get(
                    "/zmanim",
                    {
                        "cfg": "json",
                        "geonameid": geonameid,
                        "start": cursor.isoformat(),
                        "end": chunk_end.isoformat(),
                        "sec": 1,  # דיוק של שניות - כדי לעגל נכון בעצמנו
                    },
                )
                for field, values in data.get("times", {}).items():
                    if isinstance(values, str):  # טווח של יום בודד
                        values = {data.get("date", cursor.isoformat()): values}
                    merged.setdefault(field, {}).update(values)
                cursor = chunk_end + timedelta(days=1)
                time.sleep(self.pause_seconds)
            return merged

        return self._cached(f"zmanim_{geonameid}_{start}_{end}.json", load)
