"""נתוני דוגמה כדי לראות איך המסך נראה. כל הנתונים ניתנים למחיקה בממשק הניהול.
הרצה: python seed_demo.py
"""
from datetime import datetime, timedelta

from db import Base, SessionLocal, engine
import models
from models import Announcement, PrayerTime, Simcha, Tosafa

Base.metadata.create_all(engine)
db = SessionLocal()

if db.query(PrayerTime).count() == 0:
    db.add_all([
        PrayerTime(kind="shacharit", name="שחרית", label="מניין ראשון", mode="fixed", fixed_time="06:00", weekdays="0,1,2,3,4"),
        PrayerTime(kind="shacharit", name="שחרית", label="מניין שני", mode="fixed", fixed_time="07:30", weekdays="0,1,2,3,4"),
        PrayerTime(kind="shacharit", name="שחרית", label="שבת", mode="fixed", fixed_time="08:30", weekdays="6"),
        PrayerTime(kind="mincha", name="מנחה", label="", mode="relative", anchor="sunset", offset_minutes=-20, weekdays="0,1,2,3,4"),
        PrayerTime(kind="maariv", name="מעריב", label="", mode="relative", anchor="tzeit85", offset_minutes=0, weekdays="0,1,2,3,4"),
    ])

if db.query(Announcement).count() == 0:
    db.add_all([
        Announcement(title="ברוכים הבאים", body="זו הודעה לדוגמה. אפשר לערוך או למחוק אותה בממשק הניהול (/admin)."),
        Announcement(title="שיעור השבוע", body="שיעור לדוגמה אחרי תפילת ערבית.\nהכניסה חופשית."),
    ])

if db.query(Simcha).count() == 0:
    soon = datetime.now().replace(hour=19, minute=30, second=0, microsecond=0)
    db.add_all([
        Simcha(kind="בר מצווה", title="הבר מצווה לדוגמה - דוד בן יעקב", event_at=soon + timedelta(days=1), place="בית הכנסת", show_days_before=3),
        Simcha(kind="חתונה", title="חתונה לדוגמה", event_at=soon + timedelta(days=2), place="אולם לדוגמה", show_days_before=5),
    ])

if db.query(Tosafa).count() == 0:
    db.add(Tosafa(text="תוספת לדוגמה - ניתן למחוק (את הכללים האמיתיים קובעים הרב והגבאים)", prayers="shacharit,mincha,maariv"))

db.commit()
print("נתוני הדוגמה נוספו.")
