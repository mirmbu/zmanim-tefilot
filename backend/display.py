"""בניית המידע למסך התצוגה בבית הכנסת (GET /api/display).

כללי מעבר יום:
- זמני היום ותוספות בתפילה: מתחלפים בשקיעה.
- זמני תפילות, הודעות ושמחות: מתחלפים בחצות הלילה.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

import providers
import rules as rl
from anchors import ANCHOR_BY_ID, KIND_ORDER, TOSAFA_LABEL, ZMAN_ROWS
from catalog import ROUND_MINUTES
from cities import get_city
from db import get_db
from hebrew import hebrew_numeral  # noqa: F401  (לשימוש עתידי)
from models import Announcement, PrayerTime, Simcha, Tosafa
from settings_service import get_settings
from zmanim_service import day_times
from pyluach import dates

# אזור הזמן של ישראל. בחלונות נדרשת החבילה tzdata (נמצאת ב-requirements).
IL = ZoneInfo("Asia/Jerusalem")
router = APIRouter()

# שמות החודשים הלועזיים בעברית, לתצוגת התאריך.
GREG_MONTHS = ["ינואר", "פברואר", "מרץ", "אפריל", "מאי", "יוני", "יולי", "אוגוסט", "ספטמבר", "אוקטובר", "נובמבר", "דצמבר"]


# ---------- עיגולים ----------
def _nearest_min(dt):
    """מעגלת שעה לדקה הקרובה (30 שניות ומעלה עולות). זה העיגול של זמני היום במסך."""
    return (dt + timedelta(seconds=30)).replace(second=0, microsecond=0)


def _fmt(dt):
    """מעגלת לדקה הקרובה ומחזירה מחרוזת "HH:MM" להצגה."""
    return _nearest_min(dt).strftime("%H:%M")


def _floor_min(dt):
    """חותכת שניות (עיגול כלפי מטה לדקה). משמש להדלקת נרות."""
    return dt.replace(second=0, microsecond=0)


def _ceil_min(dt):
    """מעגלת כלפי מעלה לדקה שלמה (אם יש שניות עולה דקה). משמש לצאת השבת."""
    base = dt.replace(second=0, microsecond=0)
    return base + timedelta(minutes=1) if (dt.second or dt.microsecond) else base


def _floor_step(dt):
    """מעגלת כלפי מטה לכפולה של ROUND_MINUTES (5 דקות): 17:43 הופך ל-17:40. משמש לזמני התפילות."""
    return dt.replace(minute=dt.minute - dt.minute % ROUND_MINUTES, second=0, microsecond=0)


def _greg_label(d):
    """תאריך לועזי בעברית: "יום שני, 14 בדצמבר 2026"."""
    return f"יום {rl.WEEKDAYS_HE[rl.heb_dow(d)]}, {d.day} ב{GREG_MONTHS[d.month - 1]} {d.year}"


# ---------- לוח (חגים, פרשות) ----------
def _calendar(hebrew_year):
    """מחזיר את לוח Hebcal המלא (פרשות, חגים, ראש חודש) לשנה עברית. אם Hebcal לא זמין מחזיר רשימה ריקה,
    כדי שהמסך ימשיך לעבוד בלי שמות חגים.
    """
    try:
        return providers.provider.get_calendar_full(hebrew_year)
    except Exception:
        return []


def _events_for(d):
    """מחזיר עד 3 שמות אירועים (חג, ראש חודש וכד׳) שחלים בתאריך נתון, בעברית, בלי כפילויות."""
    year = rl.hebrew_parts(d)[0]
    out = []
    for it in _calendar(year):
        if it.get("date", "")[:10] == d.isoformat() and it.get("category") not in ("parashat", None):
            title = it.get("hebrew") or it.get("title")
            if title and title not in out:
                out.append(title)
    return out[:3]


def _parasha_for(saturday):
    """מחזיר את שם פרשה של שבת נתונה (בלי המילה "פרשת"), או None אם אין (למשל שבת חג)."""
    year = rl.hebrew_parts(saturday)[0]
    for it in _calendar(year):
        if it.get("category") == "parashat" and it.get("date", "")[:10] == saturday.isoformat():
            return (it.get("hebrew") or it.get("title", "")).replace("פרשת ", "", 1).strip()
    return None


# ---------- זמני תפילות ----------
def prayer_groups(db, geonameid, day):
    """מחשבת את זמני התפילות ליום אזרחי נתון.
    עוברת על כל המניינים הפעילים, מסננת לפי ימים / תקופה / ראש חודש (rules.matches),
    מחשבת שעה (קבועה, או יחסית לזמן יום ומעוגלת ל-5 דקות), מקבצת לפי תפילה וממיינת.
    מניין יחסי שלא ניתן לחשב (אין נתוני זמנים) מדולג.
    מחזירה רשימת קבוצות: {kind, name, times:[{label, time, minutes}]}.
    """
    times_cache = {}
    groups = {}
    for r in db.query(PrayerTime).filter_by(active=True).order_by(PrayerTime.sort_order, PrayerTime.id).all():
        if not rl.matches(r, day):
            continue
        if r.mode == "fixed":
            if not r.fixed_time:
                continue
            hh, mm = r.fixed_time.split(":")
            minutes = int(hh) * 60 + int(mm)
        else:
            anchor = ANCHOR_BY_ID.get(r.anchor)
            if not anchor:
                continue
            try:
                if "z" not in times_cache:
                    times_cache["z"] = day_times(geonameid, day)
            except Exception:
                continue
            base = times_cache["z"].get(anchor["field"])
            if base is None:
                continue
            dt = _floor_step(base + timedelta(minutes=r.offset_minutes))
            minutes = dt.hour * 60 + dt.minute
        groups.setdefault((r.kind, r.name), []).append(
            {"label": r.label, "time": f"{minutes // 60:02d}:{minutes % 60:02d}", "minutes": minutes}
        )
    result = []
    for (kind, name), items in groups.items():
        items.sort(key=lambda x: x["minutes"])
        result.append({"kind": kind, "name": name, "times": items})
    result.sort(key=lambda g: (KIND_ORDER.get(g["kind"], 9), g["times"][0]["minutes"]))
    return result


# ---------- זמני היום ----------
def zmanim_rows(zt):
    """ממירה את זמני היום של תאריך לשורות להצגה לפי ZMAN_ROWS (anchors.py).
    זמן שחסר בנתונים מדולג, ושורה בלי אף זמן לא מוצגת.
    """
    rows = []
    for title, methods in ZMAN_ROWS:
        items = [{"label": label, "time": _fmt(zt[field])} for field, label in methods if field in zt]
        if items:
            rows.append({"title": title, "items": items})
    return rows


def shabbat_block(geonameid, eff, s):
    """מחשבת את בלוק השבת הקרובה: שם הפרשה, הדלקת נרות (שקיעת שישי פחות candle_minutes, מעוגל למטה)
    וצאת שבת (לפי havdalah_anchor בהגדרות, מעוגל למעלה). שדה שלא ניתן לחשב נשאר None.
    """
    saturday = eff + timedelta(days=(5 - eff.weekday()) % 7)
    friday = saturday - timedelta(days=1)
    block = {"parasha": _parasha_for(saturday), "candles": None, "havdalah": None}
    try:
        sunset = day_times(geonameid, friday).get("sunset")
        if sunset:
            block["candles"] = _floor_min(sunset - timedelta(minutes=s["candle_minutes"])).strftime("%H:%M")
        anchor = ANCHOR_BY_ID.get(s["havdalah_anchor"])
        at = day_times(geonameid, saturday).get(anchor["field"]) if anchor else None
        if at:
            block["havdalah"] = _ceil_min(at + timedelta(minutes=s["havdalah_offset"])).strftime("%H:%M")
    except Exception:
        pass
    return block


# ---------- הרכבה ----------
def build_display(db, now=None):
    """מרכיבה את כל המידע שמסך התצוגה צריך (נקראת מ-GET /api/display).
    כללי מעבר יום: זמני היום והתוספות מתחלפים בשקיעה (היום האפקטיבי eff),
    וזמני תפילות / הודעות / שמחות מתחלפים בחצות (היום האזרחי today).
    כל חלק עטוף כך שתקלה (למשל Hebcal לא זמין) לא מפילה את המסך אלא נרשמת ב-errors.
    הפרמטר now משמש לבדיקות (ברירת מחדל: הזמן הנוכחי בישראל).
    """
    now = now or datetime.now(IL)
    today = now.date()
    naive_now = now.replace(tzinfo=None)
    s = get_settings(db)
    geo = s["city_geonameid"]
    city = get_city(geo) or {"geonameid": geo, "name": ""}
    errors = []

    # יום אפקטיבי לזמנים ותוספות: מתחלף בשקיעה
    eff = today
    try:
        sunset = day_times(geo, today).get("sunset")
        if sunset and now >= sunset:
            eff = today + timedelta(days=1)
    except Exception as e:
        errors.append(f"זמני היום לא זמינים: {e}")

    zmanim = []
    try:
        zmanim = zmanim_rows(day_times(geo, eff))
    except Exception as e:
        errors.append(f"זמני היום לא זמינים: {e}")

    # תוספות בתפילה (לפי היום העברי האפקטיבי)
    tosafot = []
    for t in db.query(Tosafa).filter_by(active=True).order_by(Tosafa.sort_order, Tosafa.id).all():
        if rl.matches(t, eff):
            tosafot.append(
                {"text": t.text, "prayers": [TOSAFA_LABEL[p] for p in t.prayers.split(",") if p in TOSAFA_LABEL]}
            )

    # זמני תפילות (לפי היום האזרחי)
    today_groups = prayer_groups(db, geo, today)
    tomorrow_groups = None
    mode = s["show_tomorrow"]
    show_tomorrow = mode == "always"
    if mode == "after_mincha":
        mincha = [t["minutes"] for g in today_groups if g["kind"] == "mincha" for t in g["times"]]
        show_tomorrow = bool(mincha) and naive_now.hour * 60 + naive_now.minute >= max(mincha)
    tomorrow = today + timedelta(days=1)
    if show_tomorrow:
        tomorrow_groups = prayer_groups(db, geo, tomorrow)

    # הודעות
    announcements = []
    for a in db.query(Announcement).filter_by(active=True).order_by(Announcement.sort_order, Announcement.id).all():
        if (a.start_at and a.start_at > naive_now) or (a.end_at and a.end_at < naive_now):
            continue
        announcements.append(
            {"id": a.id, "title": a.title, "body": a.body, "image_url": f"/uploads/{a.image}" if a.image else None}
        )

    # שמחות
    simchas = []
    for sm in db.query(Simcha).filter_by(active=True).order_by(Simcha.event_at).all():
        delta = (sm.event_at.date() - today).days
        if 0 <= delta <= sm.show_days_before:
            ev = sm.event_at
            simchas.append(
                {
                    "id": sm.id, "kind": sm.kind, "title": sm.title, "place": sm.place, "note": sm.note,
                    #"when": f"{_greg_label(ev.date())} · {ev.strftime('%H:%M')}",
                    "when": (
                        f"{['יום שני', 'יום שלישי', 'יום רביעי', 'יום חמישי', 'יום שישי', 'יום שבת', 'יום ראשון'][ev.weekday()]}"
                        f" · {dates.GregorianDate(ev.year, ev.month, ev.day).to_heb().hebrew_date_string()}"
                        f"{f' · {sm.event_time}' if sm.event_time else ''}"
                    ),
                    "relative": "היום" if delta == 0 else "מחר" if delta == 1 else f"בעוד {delta} ימים",
                }
            )

    return {
        "synagogue_name": s["synagogue_name"],
        "city": city,
        "server_time": now.isoformat(),
        "errors": errors,
        "date": {
            "gregorian": _greg_label(today),
            "hebrew": rl.hebrew_date_label(eff),
            # בין השקיעה לחצות היום העברי כבר הבא: "ליל שני" במקום "יום שני"
            "hebrew_weekday": (
                f"ליל {rl.WEEKDAYS_HE[rl.heb_dow(eff)]}" if eff != today else f"יום {rl.WEEKDAYS_HE[rl.heb_dow(eff)]}"
            ),
            "events": _events_for(eff),
        },
        "zmanim": {"rows": zmanim, "for_hebrew_date": rl.hebrew_date_label(eff), "shabbat": shabbat_block(geo, eff, s)},
        "tosafot": tosafot,
        "prayers": {
            "today": {"label": f"היום · יום {rl.WEEKDAYS_HE[rl.heb_dow(today)]}", "groups": today_groups},
            "tomorrow": (
                {"label": f"מחר · יום {rl.WEEKDAYS_HE[rl.heb_dow(tomorrow)]}", "groups": tomorrow_groups}
                if tomorrow_groups is not None else None
            ),
        },
        "announcements": announcements,
        "announcement_mode": s["announcement_mode"],
        "announcement_seconds": s["announcement_seconds"],
        "simchas": simchas,
    }


@router.get("/api/display")
def display(response: Response, db: Session = Depends(get_db)):
    """נקודת הקצה הציבורית של מסך התצוגה. מחזירה את build_display, בלי מטמון (no-store) כדי שהמסך תמיד יהיה עדכני."""
    response.headers["Cache-Control"] = "no-store"
    return build_display(db)
