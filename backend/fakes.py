"""ספק נתונים מדומה לבדיקות (במבנה זהה לתשובות של Hebcal)."""
from datetime import date, timedelta


class FakeProvider:
    """ספק נתונים מדומה לבדיקות: מחזיר נתונים במבנה זהה לתשובות Hebcal, בלי אינטרנט.
    להחלפת ספק אמיתי בבדיקה: providers.provider = FakeProvider().
    """
    START = date(2026, 9, 12)    # ראש השנה תשפ"ז חל בשבת -> שורה ריקה בייצוא
    END = date(2027, 10, 1)
    SKIPPED = date(2026, 10, 10)  # שבת בלי פרשה (סימולציה של חג)
    fail_zmanim = False

    def get_calendar(self, year):
        """לוח השנה המדומה לבדיקות הייצוא: ראש השנה בשבת, פרשות בכל שבת, ושבת אחת ללא פרשה."""
        items = [
            {"title": "Rosh Hashana 5787", "date": "2026-09-12", "hdate": "1 Tishrei 5787", "category": "holiday"},
            {"title": "Erev Rosh Hashana", "date": "2027-10-01", "hdate": "29 Elul 5787", "category": "holiday"},
        ]
        d = date(2026, 9, 19)
        while d < self.END:
            if d != self.SKIPPED:
                items.append({"title": "Parashat Test", "date": d.isoformat(), "hdate": "5 Cheshvan 5787",
                              "category": "parashat", "hebrew": "פרשת בראשית"})
            d += timedelta(days=7)
        return items

    def get_calendar_full(self, year):
        """לוח מלא מדומה לבדיקות מסך התצוגה: פרשה ואירוע אחד לדוגמה."""
        return [
            {"title": "Parashat Vayigash", "date": "2026-12-19", "category": "parashat", "hebrew": "פרשת ויגש"},
            {"title": "Test Event", "date": "2026-12-15", "category": "holiday", "hebrew": "אירוע לדוגמה"},
        ]

    def get_zmanim(self, geonameid, start, end):
        """זמני יום מדומים לכל יום בטווח. פלג המנחה תלוי ביום בחודש, כדי לבדוק שישי מול שבת.
        אם fail_zmanim=True מדמה נפילה של Hebcal.
        """
        if self.fail_zmanim:
            from hebcal_client import HebcalError
            raise HebcalError("אין חיבור")
        fields = {}
        d = start
        while d <= end:
            iso = d.isoformat()
            vals = {
                "alotHaShachar": "05:00:00", "misheyakir": "05:40:00", "misheyakirMachmir": "05:48:00",
                "sunrise": "06:12:10", "sofZmanShmaMGA": "08:30:00", "sofZmanShma": "09:01:59",
                "sofZmanTfillaMGA": "09:40:00", "sofZmanTfilla": "10:00:00", "chatzot": "11:45:00",
                "minchaGedola": "12:45:00", "minchaKetana": "15:30:00",
                "plagHaMincha": f"16:{d.day:02d}:00",  # תלוי ביום - בודק שישי מול שבת
                "sunset": "17:43:27", "tzeit7083deg": "18:00:00", "tzeit85deg": "18:10:05",
                "tzeit42min": "18:25:00", "tzeit50min": "18:33:00", "tzeit72min": "18:55:00",
            }
            for k, t in vals.items():
                fields.setdefault(k, {})[iso] = f"{iso}T{t}+02:00"
            d += timedelta(days=1)
        return fields
