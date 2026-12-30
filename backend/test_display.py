"""בדיקות למסך התצוגה, כללי הסינון, ההתחברות וממשק הניהול. הרצה: python test_display.py"""
import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "t.db")

from datetime import date, datetime
from io import BytesIO
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

import mailer
import main
import providers
import rules as rl
from db import SessionLocal
from display import build_display
from fakes import FakeProvider
from models import Announcement, PrayerTime, Simcha, Tosafa, User
from security import hash_password

IL = ZoneInfo("Asia/Jerusalem")
providers.provider = FakeProvider()
db = SessionLocal()


def at(y, m, d, hh, mm):
    """בונה זמן מודע-אזור-זמן בישראל לבדיקות (שנה, חודש, יום, שעה, דקה)."""
    return datetime(y, m, d, hh, mm, tzinfo=IL)


def test_rules():
    """בודק את חוקי התאריכים והסינון (rules.py): תאריך עברי, ימי שבוע, טווחי תאריכים
    (כולל טווח שעובר את ראש השנה) וראש חודש.
    """
    assert rl.hebrew_date_label(date(2026, 12, 14)) == "ד׳ בטבת תשפ״ז"
    assert rl.heb_dow(date(2026, 12, 14)) == 1          # שני
    assert rl.heb_dow(date(2026, 12, 19)) == 6          # שבת
    assert rl.is_rosh_chodesh(date(2026, 12, 11))        # א׳ בטבת
    assert not rl.is_rosh_chodesh(date(2026, 12, 14))

    class R:  # כלל ללא סינון
        """כלל דמה בלי סינון, כדי לבדוק כל סוג סינון בנפרד."""
        weekdays = None; month_from = day_from = month_to = day_to = None; rosh_chodesh = "any"

    r = R()
    r.weekdays = "0,1,2"
    assert rl.matches(r, date(2026, 12, 14)) and not rl.matches(r, date(2026, 12, 17))
    r.weekdays = None
    r.month_from, r.day_from, r.month_to, r.day_to = 10, 1, 10, 10   # א'-י' בטבת
    assert rl.matches(r, date(2026, 12, 14)) and not rl.matches(r, date(2026, 12, 25))
    r.month_from, r.day_from, r.month_to, r.day_to = 8, 7, 1, 15     # ז' חשון עד ט"ו ניסן
    assert rl.matches(r, date(2026, 12, 14)) and not rl.matches(r, date(2027, 9, 1))
    r.month_from, r.day_from, r.month_to, r.day_to = 1, 16, 7, 22    # טווח שעובר את ראש השנה
    assert rl.matches(r, date(2026, 9, 1)) and not rl.matches(r, date(2026, 12, 14))
    r.month_from = r.day_from = r.month_to = r.day_to = None
    r.rosh_chodesh = "only"
    assert rl.matches(r, date(2026, 12, 11)) and not rl.matches(r, date(2026, 12, 14))
    r.rosh_chodesh = "exclude"
    assert not rl.matches(r, date(2026, 12, 11)) and rl.matches(r, date(2026, 12, 14))


def test_display():
    """בודק את בניית נתוני המסך: מעבר יום בשקיעה מול חצות, עיגולים, תוספות, הודעות, הצגת מחר אחרי מנחה,
    והמשך פעולה כש-Hebcal לא זמין.
    """
    db.add_all([
        PrayerTime(kind="shacharit", name="שחרית", label="א", mode="fixed", fixed_time="06:00", weekdays="0,1,2,3,4"),
        PrayerTime(kind="shacharit", name="שחרית", label="שבת", mode="fixed", fixed_time="08:30", weekdays="6"),
        PrayerTime(kind="mincha", name="מנחה", mode="relative", anchor="sunset", offset_minutes=-20),
        PrayerTime(kind="maariv", name="מעריב", mode="relative", anchor="tzeit85", offset_minutes=3),
        Tosafa(text="תוספת בטבת", prayers="shacharit,maariv", month_from=10, day_from=1, month_to=10, day_to=10),
        Tosafa(text="לא בתוקף", prayers="", month_from=1, day_from=1, month_to=1, day_to=5),
        Announcement(title="פעילה", body="x"),
        Announcement(title="בעתיד", body="x", start_at=datetime(2027, 1, 1)),
        Announcement(title="פגה", body="x", end_at=datetime(2026, 12, 1)),
        Simcha(kind="חתונה", title="היום", event_at=datetime(2026, 12, 14, 20, 0), show_days_before=0),
        Simcha(kind="ברית", title="עוד 3", event_at=datetime(2026, 12, 17, 9, 0), show_days_before=3),
        Simcha(kind="בר מצווה", title="עוד 5 (מוקדם מדי)", event_at=datetime(2026, 12, 19, 9, 0), show_days_before=2),
    ])
    db.commit()

    # יום שני 14.12.2026 בבוקר: לפני שקיעה
    d = build_display(db, at(2026, 12, 14, 10, 0))
    assert d["date"]["hebrew"] == "ד׳ בטבת תשפ״ז" and d["date"]["hebrew_weekday"] == "יום שני"
    assert d["date"]["gregorian"] == "יום שני, 14 בדצמבר 2026"
    titles = {r["title"]: r["items"] for r in d["zmanim"]["rows"]}
    assert titles["הנץ החמה"][0]["time"] == "06:12"                 # 06:12:10 -> דקה קרובה
    assert [i["time"] for i in titles['סוף זמן ק"ש']] == ["08:30", "09:02"]  # 09:01:59 מעוגל למעלה
    assert "הנחת תפילין" in titles and len(titles["צאת הכוכבים"]) == 5
    # שעה עשירית בשלוש שיטות (9/12 מהיום), לפי הנתונים המדומים: נץ 06:12:10, שקיעה 17:43:27
    ninth = {i["label"]: i["time"] for i in titles["שעה עשירית"]}
    assert ninth == {'גר"א': "14:51", 'מג"א 72': "15:26", 'מג"א 16.1°': "15:27"}, ninth
    assert [t["text"] for t in d["tosafot"]] == ["תוספת בטבת"]
    assert d["tosafot"][0]["prayers"] == ["שחרית", "מעריב"]
    groups = {g["kind"]: g for g in d["prayers"]["today"]["groups"]}
    assert [t["time"] for t in groups["shacharit"]["times"]] == ["06:00"]   # שבת לא מופיע ביום שני
    assert groups["mincha"]["times"][0]["time"] == "17:20"                    # 17:23:27 -> 17:20
    assert groups["maariv"]["times"][0]["time"] == "18:10"                    # 18:13:05 -> 18:10
    assert d["prayers"]["tomorrow"] is None                                   # לפני מנחה
    assert [a["title"] for a in d["announcements"]] == ["פעילה"]
    assert d["zmanim"]["shabbat"]["parasha"] == "ויגש"
    assert d["zmanim"]["shabbat"]["candles"] == "17:25"     # 17:43:27 - 18 = 17:25:27 -> מטה
    assert d["zmanim"]["shabbat"]["havdalah"] == "18:11"    # 18:10:05 -> מעלה

    # אחרי השקיעה (18:00): זמנים ותוספות עוברים ליום הבא, זמני תפילות נשארים של היום האזרחי
    d = build_display(db, at(2026, 12, 14, 18, 0))
    assert d["date"]["hebrew"] == "ה׳ בטבת תשפ״ז" and d["date"]["hebrew_weekday"] == "ליל שלישי"
    assert d["date"]["events"] == ["אירוע לדוגמה"]
    assert d["prayers"]["today"]["label"].endswith("שני")
    assert d["prayers"]["tomorrow"] is not None                               # אחרי מנחה (17:20)
    assert d["prayers"]["tomorrow"]["label"].endswith("שלישי")

    # חצות הלילה: היום האזרחי מתחלף (גם בלי קשר לשקיעה)
    d = build_display(db, at(2026, 12, 15, 0, 30))
    assert d["prayers"]["today"]["label"].endswith("שלישי")
    assert d["date"]["gregorian"].startswith("יום שלישי, 15")
    assert [s["title"] for s in d["simchas"]] == ["עוד 3"]

    # נפילת Hebcal: המסך ממשיך לעבוד עם מה שיש
    providers.provider.fail_zmanim = True
    import zmanim_service
    zmanim_service._mem.clear()
    d = build_display(db, at(2026, 12, 14, 10, 0))
    providers.provider.fail_zmanim = False
    zmanim_service._mem.clear()
    assert d["errors"] and d["zmanim"]["rows"] == []
    groups = {g["kind"]: g for g in d["prayers"]["today"]["groups"]}
    assert "shacharit" in groups and "mincha" not in groups
    assert d["announcements"]


def test_simchas_window():
    """בודק שכל שמחה מוצגת רק בחלון הימים שהוגדר לה (עד יום האירוע) ושהתווית היחסית נכונה."""
    d = build_display(db, at(2026, 12, 14, 10, 0))
    titles = [s["title"] for s in d["simchas"]]
    assert titles == ["היום", "עוד 3"], titles   # ברית: 3 ימים מראש = כבר מוצגת
    d = build_display(db, at(2026, 12, 15, 10, 0))
    assert [s["title"] for s in d["simchas"]] == ["עוד 3"]
    assert d["simchas"][0]["relative"] == "בעוד 2 ימים"
    d = build_display(db, at(2026, 12, 17, 10, 0))   # יום האירוע + האירוע של עוד יומיים
    assert [s["title"] for s in d["simchas"]] == ["עוד 3", "עוד 5 (מוקדם מדי)"]


def test_api_auth_and_admin():
    """בודק דרך ה-API: התחברות, הרשאות גבאי מול מנהל ראשי, CRUD של מניינים/הודעות/שמחות/תוספות,
    העלאת תמונה, הגדרות, מגבלת 7 משתמשים ושחזור סיסמה.
    """
    client = TestClient(main.app)

    # בלי התחברות
    assert client.get("/api/admin/prayer-times").status_code == 401
    assert client.get("/api/display").status_code == 200  # המסך ציבורי

    db.add(User(username="main", email="main@x.co", password_hash=hash_password("secret123"), is_main=True))
    db.commit()
    assert client.post("/api/auth/login", json={"username": "main", "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json={"username": "main", "password": "secret123"}).status_code == 200
    assert client.get("/api/auth/me").json()["is_main"] is True

    # מנהל ראשי יוצר גבאי
    r = client.post("/api/admin/users", json={"username": "gabay", "email": "g@x.co", "password": "gabay1234"})
    assert r.status_code == 201, r.text
    assert client.post("/api/admin/users", json={"username": "gabay", "email": "other@x.co", "password": "gabay1234"}).status_code == 400

    # CRUD של זמני תפילות
    body = {"kind": "mincha", "name": "מנחה", "mode": "relative", "anchor": "sunset", "offset_minutes": -15,
            "weekdays": [0, 1, 2, 3, 4], "month_from": 10, "day_from": 1, "month_to": 10, "day_to": 29}
    r = client.post("/api/admin/prayer-times", json=body)
    assert r.status_code == 201, r.text
    item = r.json()
    assert item["weekdays"] == [0, 1, 2, 3, 4] and item["month_from"] == 10
    item_id = item["id"]
    assert client.put(f"/api/admin/prayer-times/{item_id}", json=dict(body, offset_minutes=-10)).json()["offset_minutes"] == -10
    bad = dict(body, mode="fixed", fixed_time=None)
    assert client.post("/api/admin/prayer-times", json=bad).status_code == 422            # חסרה שעה
    assert client.post("/api/admin/prayer-times", json=dict(body, day_to=None)).status_code == 422  # טווח חלקי
    # כל 7 הימים נשמרים כ"כל הימים"
    r = client.post("/api/admin/prayer-times", json=dict(body, weekdays=[0, 1, 2, 3, 4, 5, 6]))
    assert r.json()["weekdays"] is None
    assert client.delete(f"/api/admin/prayer-times/{r.json()['id']}").status_code == 204

    # תוספות: מנהל ראשי בלבד
    t = client.post("/api/admin/tosafot", json={"text": "בדיקה", "prayers": ["mincha"], "rosh_chodesh": "only"})
    assert t.status_code == 201 and t.json()["prayers"] == ["mincha"]
    assert client.get("/api/admin/settings").status_code == 200

    # שמחות והודעות
    assert client.post("/api/admin/simchas", json={"kind": "ברית", "title": "x", "event_at": "2026-12-20T10:00", "show_days_before": 9}).status_code == 422
    assert client.post("/api/admin/simchas", json={"kind": "ברית", "title": "x", "event_at": "2026-12-20T10:00", "show_days_before": 5}).status_code == 201
    assert client.post("/api/admin/announcements", json={"title": "", "body": ""}).status_code == 422
    assert client.post("/api/admin/announcements", json={"body": "שלום", "start_at": "2026-12-20T10:00", "end_at": "2026-12-21T10:00"}).status_code == 201

    # העלאת תמונה
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 50
    up = client.post("/api/admin/upload", files={"file": ("a.png", BytesIO(png), "image/png")})
    assert up.status_code == 200 and up.json()["url"].startswith("/uploads/")
    assert client.get(up.json()["url"]).status_code == 200
    assert client.post("/api/admin/upload", files={"file": ("a.png", BytesIO(b"nope"), "image/png")}).status_code == 400
    assert client.post("/api/admin/upload", files={"file": ("a.txt", BytesIO(b"x"), "text/plain")}).status_code == 400

    # הגדרות
    s = client.get("/api/admin/settings").json()
    s["city_geonameid"] = 294801
    assert client.put("/api/admin/settings", json=s).json()["city_geonameid"] == 294801
    s["city_geonameid"] = 5
    assert client.put("/api/admin/settings", json=s).status_code == 422
    client.post("/api/auth/logout")
    assert client.get("/api/auth/me").status_code == 401

    # גבאי: מותר בזמני תפילות, אסור בתוספות/הגדרות/משתמשים
    g = TestClient(main.app)
    assert g.post("/api/auth/login", json={"username": "gabay", "password": "gabay1234"}).status_code == 200
    assert g.get("/api/admin/prayer-times").status_code == 200
    assert g.get("/api/admin/tosafot").status_code == 403
    assert g.get("/api/admin/settings").status_code == 403
    assert g.get("/api/admin/users").status_code == 403

    # מגבלת 7 משתמשים
    m = TestClient(main.app)
    m.post("/api/auth/login", json={"username": "main", "password": "secret123"})
    for i in range(5):
        assert m.post("/api/admin/users", json={"username": f"u{i}", "email": f"u{i}@x.co", "password": "password1"}).status_code == 201
    assert m.post("/api/admin/users", json={"username": "u9", "email": "u9@x.co", "password": "password1"}).status_code == 400
    assert m.delete("/api/admin/users/1").status_code == 400  # לא מוחקים את המנהל הראשי

    # שחזור סיסמה במייל
    sent = {}
    mailer.send_email = lambda to, subject, body: sent.update(to=to, body=body)
    import auth
    auth.send_email = mailer.send_email
    assert client.post("/api/auth/forgot", json={"email": "nobody@x.co"}).status_code == 200
    assert not sent                                       # לא נחשף אם המייל קיים
    assert client.post("/api/auth/forgot", json={"email": "g@x.co"}).status_code == 200
    token = sent["body"].split("token=")[1].split()[0]
    assert client.post("/api/auth/reset", json={"token": "bad", "new_password": "newpass123"}).status_code == 400
    assert client.post("/api/auth/reset", json={"token": token, "new_password": "newpass123"}).status_code == 200
    assert client.post("/api/auth/reset", json={"token": token, "new_password": "again12345"}).status_code == 400  # שימוש חד-פעמי
    assert g.get("/api/auth/me").status_code == 401       # התחברויות ישנות נותקו
    assert client.post("/api/auth/login", json={"username": "gabay", "password": "newpass123"}).status_code == 200


if __name__ == "__main__":
    test_rules()
    test_display()
    test_simchas_window()
    test_api_auth_and_admin()
    print("כל בדיקות התצוגה והניהול עברו")
