"""ממשק הניהול: CRUD להודעות, שמחות, זמני תפילות, תוספות, הגדרות ומשתמשים."""
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel, Field, field_validator, model_validator
from sqlalchemy.orm import Session

import cities
from anchors import ANCHOR_BY_ID, ANCHORS, PRAYER_KINDS, TOSAFA_PRAYERS
from auth import MAX_USERS, current_user, main_user, user_out
from db import get_db
from models import Announcement, PrayerTime, SessionToken, Simcha, Tosafa, User
from security import hash_password
from settings_service import DEFAULTS, get_settings, save_settings

# תיקיית התמונות שהועלו להודעות (מוגשת בכתובת /uploads).
UPLOAD_DIR = Path(__file__).parent / "uploads"
# גודל מקסימלי לתמונה: 5MB.
MAX_UPLOAD = 5 * 1024 * 1024

router = APIRouter(prefix="/api/admin", tags=["admin"])

# החודשים העבריים לבוחרי התאריך בטפסים: (מספר חודש, תווית). המספרים תואמים ל-rules.py.
MONTHS = [
    (7, "תשרי"), (8, "חשון"), (9, "כסלו"), (10, "טבת"), (11, "שבט"), (12, "אדר / אדר א׳"),
    (13, "אדר ב׳"), (1, "ניסן"), (2, "אייר"), (3, "סיון"), (4, "תמוז"), (5, "אב"), (6, "אלול"),
]


# ---------- סכמות ----------
def _csv_to_list(v, cast=str):
    """ממיר מחרוזת מופרדת בפסיקים מה-DB (למשל "0,1,2") לרשימה.
    cast קובע את סוג הפריטים (int או str). מחזיר None אם המחרוזת ריקה.
    ערך שאינו מחרוזת (למשל רשימה שכבר הומרה) מוחזר כמו שהוא.
    """
    if isinstance(v, str):
        items = [cast(x) for x in v.split(",") if x.strip() != ""]
        return items or None
    return v


class RuleIn(BaseModel):
    """שדות סינון משותפים לזמני תפילות ולתוספות: ימי שבוע, טווח תאריכים עבריים וראש חודש.
    כדי להוסיף סוג סינון חדש: להוסיף כאן שדה, ב-models.RuleMixin, בפונקציה rules.matches
    ובטופס RuleFilter בפרונט (admin/ui.jsx).
    """
    weekdays: Optional[list[int]] = None  # 0=ראשון ... 6=שבת; ריק = כל הימים
    month_from: Optional[int] = Field(None, ge=1, le=13)
    day_from: Optional[int] = Field(None, ge=1, le=30)
    month_to: Optional[int] = Field(None, ge=1, le=13)
    day_to: Optional[int] = Field(None, ge=1, le=30)
    rosh_chodesh: Literal["any", "only", "exclude"] = "any"

    @field_validator("weekdays")
    @classmethod
    def _weekdays(cls, v):
        """בודק שימי השבוע בטווח 0-6, מסיר כפילויות וממיין.
        רשימה ריקה הופכת ל-None, כלומר "כל הימים".
        """
        if v is not None:
            if any(x < 0 or x > 6 for x in v):
                raise ValueError("יום שבוע לא תקין")
            v = sorted(set(v))
        return v or None

    @model_validator(mode="after")
    def _range(self):
        """מוודא שטווח התאריכים מלא (חודש ויום גם ב"מ-" וגם ב"עד") או ריק לגמרי."""
        vals = [self.month_from, self.day_from, self.month_to, self.day_to]
        if any(x is not None for x in vals) and not all(x is not None for x in vals):
            raise ValueError("בטווח תאריכים יש למלא חודש ויום גם ב'מ-' וגם ב'עד'")
        return self


class PrayerTimeIn(RuleIn):
    """נתוני מניין כפי שנשלחים מהממשק: סוג תפילה, שם, תווית, אופן קביעת השעה
    (קבועה או יחסית לזמן יום) ופילטרים.
    """
    kind: Literal["shacharit", "mincha", "maariv", "other"]
    name: str = Field(min_length=1, max_length=80)
    label: str = Field(default="", max_length=80)
    mode: Literal["fixed", "relative"] = "fixed"
    fixed_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    anchor: Optional[str] = None
    offset_minutes: int = Field(default=0, ge=-300, le=300)
    sort_order: int = 0
    active: bool = True

    @model_validator(mode="after")
    def _mode(self):
        """בשעה קבועה חייבת להיות שעה; בשעה יחסית חייב להיבחר זמן יום מוכר (מ-anchors.py)."""
        if self.mode == "fixed" and not self.fixed_time:
            raise ValueError("יש להזין שעה")
        if self.mode == "relative" and self.anchor not in ANCHOR_BY_ID:
            raise ValueError("יש לבחור זמן יום")
        return self


class PrayerTimeOut(PrayerTimeIn):
    """מניין כפי שמוחזר לממשק (כולל id). ימי השבוע מומרים מהמחרוזת שב-DB לרשימה."""
    id: int
    model_config = {"from_attributes": True}

    @field_validator("weekdays", mode="before")
    @classmethod
    def _wd(cls, v):
        """ממיר את weekdays מהמחרוזת שב-DB לרשימת מספרים."""
        return _csv_to_list(v, int)


class TosafaIn(RuleIn):
    """נתוני תוספת בתפילה: טקסט, באילו תפילות, ופילטרים (ימים / תקופה / ראש חודש)."""
    text: str = Field(min_length=1, max_length=300)
    prayers: list[Literal["shacharit", "musaf", "mincha", "maariv"]] = []
    sort_order: int = 0
    active: bool = True


class TosafaOut(TosafaIn):
    """תוספת כפי שמוחזרת לממשק (כולל id). ימים ותפילות מומרים מהמחרוזות שב-DB לרשימות."""
    id: int
    model_config = {"from_attributes": True}

    @field_validator("weekdays", mode="before")
    @classmethod
    def _wd(cls, v):
        """ממיר את weekdays מהמחרוזת שב-DB לרשימת מספרים."""
        return _csv_to_list(v, int)

    @field_validator("prayers", mode="before")
    @classmethod
    def _pr(cls, v):
        """ממיר את prayers מהמחרוזת שב-DB ("shacharit,mincha") לרשימה; ריק הופך לרשימה ריקה."""
        return _csv_to_list(v) or []


class AnnouncementIn(BaseModel):
    """נתוני הודעה: כותרת, טקסט, תמונה (שם קובץ), חלון זמן הצגה, סדר והפעלה."""
    title: str = Field(default="", max_length=200)
    body: str = Field(default="", max_length=3000)
    image: Optional[str] = None
    start_at: Optional[datetime] = None
    end_at: Optional[datetime] = None
    sort_order: int = 0
    active: bool = True

    @model_validator(mode="after")
    def _content(self):
        """הודעה חייבת להכיל כותרת, טקסט או תמונה, וזמן הסיום לא יכול להיות לפני ההתחלה."""
        if not (self.title.strip() or self.body.strip() or self.image):
            raise ValueError("הודעה צריכה כותרת, טקסט או תמונה")
        if self.start_at and self.end_at and self.end_at < self.start_at:
            raise ValueError("זמן הסיום מוקדם מזמן ההתחלה")
        return self


class AnnouncementOut(AnnouncementIn):
    """הודעה כפי שמוחזרת לממשק (כולל id)."""
    id: int
    model_config = {"from_attributes": True}


class SimchaIn(BaseModel):
    """נתוני שמחה: סוג, שמות, מועד, מקום, הערה, ומספר הימים מראש (0-5) שבהם היא מוצגת במסך."""
    kind: str = Field(min_length=1, max_length=40)
    title: str = Field(min_length=1, max_length=200)
    event_at: datetime
    event_time: Optional[str] = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    place: str = Field(default="", max_length=200)
    note: str = Field(default="", max_length=300)
    show_days_before: int = Field(default=1, ge=0, le=5)
    active: bool = True


class SimchaOut(SimchaIn):
    """שמחה כפי שמוחזרת לממשק (כולל id)."""
    id: int
    model_config = {"from_attributes": True}


# ---------- המרות DB ----------
def to_db(d):
    """ממיר מילון מסכמה לפורמט ששומרים ב-DB:
    רשימת ימי שבוע הופכת למחרוזת מופרדת בפסיקים (ריקה או כל 7 הימים = None),
    ורשימת תפילות הופכת למחרוזת.
    """
    if "weekdays" in d:
        wd = d["weekdays"]
        d["weekdays"] = None if (not wd or len(wd) == 7) else ",".join(str(x) for x in wd)
    if "prayers" in d:
        d["prayers"] = ",".join(d["prayers"])
    return d


def make_crud(path, Model, In, Out, dep, order):
    """יוצר ורושם ב-router ארבע נקודות קצה סטנדרטיות (רשימה / יצירה / עדכון / מחיקה) לטבלה.
    path = הכתובת, Model = טבלת DB, In = סכמת קלט, Out = סכמת פלט,
    dep = ההרשאה הנדרשת (current_user לכל גבאי, main_user למנהל ראשי בלבד), order = מיון הרשימה.
    כדי להוסיף משאב חדש מספיק להגדיר טבלה וסכמות ולקרוא לפונקציה הזו.
    """
    r = APIRouter(prefix=path, dependencies=[Depends(dep)])

    @r.get("", response_model=list[Out])
    def list_items(db: Session = Depends(get_db)):
        """מחזיר את כל הפריטים של הטבלה לפי המיון שהוגדר."""
        return db.query(Model).order_by(*order).all()

    @r.post("", response_model=Out, status_code=201)
    def create_item(data: In, db: Session = Depends(get_db)):
        """יוצר פריט חדש מהנתונים שנשלחו ומחזיר אותו (קוד 201)."""
        obj = Model(**to_db(data.model_dump()))
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @r.put("/{item_id}", response_model=Out)
    def update_item(item_id: int, data: In, db: Session = Depends(get_db)):
        """מעדכן פריט קיים לפי מזהה. מחזיר 404 אם לא נמצא."""
        obj = db.get(Model, item_id)
        if not obj:
            raise HTTPException(404, "לא נמצא")
        for k, v in to_db(data.model_dump()).items():
            setattr(obj, k, v)
        db.commit()
        db.refresh(obj)
        return obj

    @r.delete("/{item_id}", status_code=204)
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        """מוחק פריט לפי מזהה. מחזיר 404 אם לא נמצא."""
        obj = db.get(Model, item_id)
        if not obj:
            raise HTTPException(404, "לא נמצא")
        db.delete(obj)
        db.commit()

    router.include_router(r)


# גבאים (כל משתמש פעיל): זמני תפילות, הודעות, שמחות, תוספות בתפילה והגדרות
make_crud("/prayer-times", PrayerTime, PrayerTimeIn, PrayerTimeOut, current_user, [PrayerTime.kind, PrayerTime.sort_order, PrayerTime.id])
make_crud("/announcements", Announcement, AnnouncementIn, AnnouncementOut, current_user, [Announcement.sort_order, Announcement.id])
make_crud("/simchas", Simcha, SimchaIn, SimchaOut, current_user, [Simcha.event_at])
make_crud("/tosafot", Tosafa, TosafaIn, TosafaOut, current_user, [Tosafa.sort_order, Tosafa.id])


# ---------- העלאת תמונות ----------
_MAGIC = {
    "image/png": (b"\x89PNG", ".png"),
    "image/jpeg": (b"\xff\xd8", ".jpg"),
    "image/gif": (b"GIF8", ".gif"),
    "image/webp": (b"RIFF", ".webp"),
}


@router.post("/upload")
def upload(file: UploadFile, user: User = Depends(current_user)):
    """מעלה תמונה להודעה. בודק סוג קובץ, גודל (עד MAX_UPLOAD) ותוכן אמיתי (magic bytes),
    שומר בשם אקראי בתיקיית uploads ומחזיר את שם הקובץ וכתובתו.
    """
    kind = _MAGIC.get(file.content_type)
    if not kind:
        raise HTTPException(400, "אפשר להעלות תמונות בלבד (PNG, JPG, GIF, WEBP)")
    data = file.file.read(MAX_UPLOAD + 1)
    if len(data) > MAX_UPLOAD:
        raise HTTPException(400, "התמונה גדולה מדי (עד 5MB)")
    if not data.startswith(kind[0]):
        raise HTTPException(400, "הקובץ אינו תמונה תקינה")
    UPLOAD_DIR.mkdir(exist_ok=True)
    name = f"{uuid4().hex}{kind[1]}"
    (UPLOAD_DIR / name).write_bytes(data)
    return {"filename": name, "url": f"/uploads/{name}"}


# ---------- נתוני עזר לטפסים ----------
@router.get("/meta")
def meta(user: User = Depends(current_user)):
    """נתוני עזר לטפסי הניהול: זמני יום, סוגי תפילה, חודשים עבריים ומגבלת משתמשים.
    הפרונט טוען אותם פעם אחת אחרי ההתחברות (MetaContext).
    """
    return {
        "anchors": [{"id": a["id"], "label": a["label"]} for a in ANCHORS],
        "prayer_kinds": PRAYER_KINDS,
        "tosafa_prayers": TOSAFA_PRAYERS,
        "months": [{"id": i, "label": n} for i, n in MONTHS],
        "max_users": MAX_USERS,
    }


# ----------הגדרות  (כל הגבאים)----------
class SettingsIn(BaseModel):
    """סכמת ההגדרות הכלליות, עם בדיקות תקינות.
    להוספת הגדרה חדשה: להוסיף כאן, ב-settings_service.DEFAULTS ובטופס admin/SettingsTab.jsx.
    """
    synagogue_name: str = Field(min_length=1, max_length=120)
    city_geonameid: int
    announcement_seconds: int = Field(ge=4, le=120)
    announcement_mode: Literal["rotate", "all"]
    show_tomorrow: Literal["never", "after_mincha", "always"]
    candle_minutes: int = Field(ge=0, le=90)
    havdalah_anchor: str
    havdalah_offset: int = Field(ge=-30, le=90)

    @model_validator(mode="after")
    def _check(self):
        """בודק שהעיר קיימת ברשימת היישובים ושזמן צאת השבת הוא אחד מהזמנים המוכרים."""
        if not cities.get_city(self.city_geonameid):
            raise ValueError("עיר לא מוכרת")
        if self.havdalah_anchor not in ANCHOR_BY_ID:
            raise ValueError("זמן צאת שבת לא מוכר")
        return self


@router.get("/settings")
def read_settings(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """מחזיר את ההגדרות הנוכחיות."""
    return get_settings(db)


@router.put("/settings")
def write_settings(data: SettingsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """שומר את ההגדרות ומחזיר אותן אחרי השמירה."""
    save_settings(db, {k: v for k, v in data.model_dump().items() if k in DEFAULTS})
    return get_settings(db)


# ---------- משתמשים (מנהל ראשי) ----------
class UserCreate(BaseModel):
    """נתונים ליצירת משתמש חדש: שם משתמש, מייל וסיסמה ראשונית."""
    username: str = Field(min_length=2, max_length=60)
    email: str = Field(min_length=5, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8)


class UserUpdate(BaseModel):
    """שינויים אפשריים במשתמש: מייל, הפעלה/השבתה, סיסמה חדשה. שדה שלא נשלח לא משתנה."""
    email: Optional[str] = Field(default=None, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=8)


@router.get("/users")
def list_users(user: User = Depends(main_user), db: Session = Depends(get_db)):
    """רשימת כל המשתמשים (בלי סיסמאות). מנהל ראשי בלבד."""
    return [user_out(u) for u in db.query(User).order_by(User.id).all()]


@router.post("/users", status_code=201)
def create_user(data: UserCreate, user: User = Depends(main_user), db: Session = Depends(get_db)):
    """יוצר משתמש (גבאי). מגביל ל-MAX_USERS, בודק שם משתמש ומייל ייחודיים, ושומר סיסמה מגובבת."""
    if db.query(User).count() >= MAX_USERS:
        raise HTTPException(400, f"אפשר ליצור עד {MAX_USERS} משתמשים")
    username, email = data.username.strip(), data.email.strip().lower()
    if db.query(User).filter((User.username == username) | (User.email == email)).first():
        raise HTTPException(400, "שם המשתמש או המייל כבר קיימים")
    u = User(username=username, email=email, password_hash=hash_password(data.password))
    db.add(u)
    db.commit()
    return user_out(u)


@router.put("/users/{user_id}")
def update_user(user_id: int, data: UserUpdate, user: User = Depends(main_user), db: Session = Depends(get_db)):
    """מעדכן מייל, הפעלה/השבתה או סיסמה. השבתה או שינוי סיסמה מנתקים את המשתמש מכל המכשירים.
    אי אפשר להשבית את המנהל הראשי.
    """
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "לא נמצא")
    if data.email is not None:
        email = data.email.strip().lower()
        if db.query(User).filter(User.email == email, User.id != u.id).first():
            raise HTTPException(400, "המייל כבר קיים")
        u.email = email
    if data.is_active is not None:
        if u.is_main and not data.is_active:
            raise HTTPException(400, "אי אפשר להשבית את המנהל הראשי")
        u.is_active = data.is_active
        if not data.is_active:
            db.query(SessionToken).filter_by(user_id=u.id).delete()
    if data.password:
        u.password_hash = hash_password(data.password)
        db.query(SessionToken).filter_by(user_id=u.id).delete()
    db.commit()
    return user_out(u)


@router.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int, user: User = Depends(main_user), db: Session = Depends(get_db)):
    """מוחק משתמש וניתוקיו. אי אפשר למחוק את המנהל הראשי."""
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(404, "לא נמצא")
    if u.is_main:
        raise HTTPException(400, "אי אפשר למחוק את המנהל הראשי")
    db.query(SessionToken).filter_by(user_id=u.id).delete()
    db.delete(u)
    db.commit()
