"""הגדרת טבלאות מסד הנתונים (SQLAlchemy).
שימו לב: הוספת עמודה לטבלה קיימת לא תתעדכן אוטומטית. צריך למחוק את synagogue.db (הנתונים יימחקו)
או להשתמש בכלי מיגרציות כמו Alembic."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


def _now():
    """הזמן הנוכחי המקומי, ברירת מחדל לשדות created_at."""
    return datetime.now()


class User(Base):
    """משתמש מערכת (גבאי או מנהל ראשי). הסיסמה נשמרת מגובבת בלבד. is_main = מנהל ראשי."""
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(60), unique=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    password_hash: Mapped[str] = mapped_column(String(300))
    is_main: Mapped[bool] = mapped_column(Boolean, default=False)  # מנהל ראשי
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_now)


class SessionToken(Base):
    """התחברות פעילה. נשמר רק גיבוב (hash) של האסימון שבעוגיית הדפדפן, ותאריך תפוגה."""
    __tablename__ = "sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime)


class PasswordReset(Base):
    """בקשת שחזור סיסמה: גיבוב אסימון, תוקף ושימוש חד-פעמי."""
    __tablename__ = "password_resets"
    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class Setting(Base):
    """הגדרה כללית של המערכת בצורת מפתח וערך (JSON). ברירות המחדל ב-settings_service.DEFAULTS."""
    __tablename__ = "settings"
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(Text)  # JSON


class RuleMixin:
    """שדות סינון משותפים: ימי שבוע, טווח תאריכים עבריים, ראש חודש."""

    weekdays: Mapped[str | None] = mapped_column(String(20), nullable=True)  # "0,1,2" (0=ראשון); ריק = כל הימים
    month_from: Mapped[int | None] = mapped_column(Integer, nullable=True)
    day_from: Mapped[int | None] = mapped_column(Integer, nullable=True)
    month_to: Mapped[int | None] = mapped_column(Integer, nullable=True)
    day_to: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rosh_chodesh: Mapped[str] = mapped_column(String(10), default="any")  # any / only / exclude


class PrayerTime(Base, RuleMixin):
    """מניין אחד במסך. mode=fixed -> fixed_time; mode=relative -> anchor + offset_minutes.
    שדות הסינון (ימים / תקופה / ראש חודש) מגיעים מ-RuleMixin.
    """
    __tablename__ = "prayer_times"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(20))  # shacharit / mincha / maariv / other
    name: Mapped[str] = mapped_column(String(80))  # שם להצגה, למשל "שחרית"
    label: Mapped[str] = mapped_column(String(80), default="")  # למשל "מניין ראשון"
    mode: Mapped[str] = mapped_column(String(10), default="fixed")  # fixed / relative
    fixed_time: Mapped[str | None] = mapped_column(String(5), nullable=True)  # "06:30"
    anchor: Mapped[str | None] = mapped_column(String(30), nullable=True)
    offset_minutes: Mapped[int] = mapped_column(Integer, default=0)  # שלילי = לפני
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Tosafa(Base, RuleMixin):
    """תוספת בתפילה / הערה ליום. הכללים נקבעים על ידי הגבאים והרב."""

    __tablename__ = "tosafot"
    id: Mapped[int] = mapped_column(primary_key=True)
    text: Mapped[str] = mapped_column(String(300))
    prayers: Mapped[str] = mapped_column(String(60), default="")  # "shacharit,mincha"; ריק = כללי
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Announcement(Base):
    """הודעה למרכז המסך, עם תמונה אופציונלית וחלון זמן הצגה."""
    __tablename__ = "announcements"
    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    image: Mapped[str | None] = mapped_column(String(200), nullable=True)
    start_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    end_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Simcha(Base):
    """שמחה בקהילה. מוצגת מ-show_days_before ימים לפני האירוע ועד יום האירוע."""
    __tablename__ = "simchas"
    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(200))
    event_at: Mapped[datetime] = mapped_column(DateTime)
    event_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    place: Mapped[str] = mapped_column(String(200), default="")
    note: Mapped[str] = mapped_column(String(300), default="")
    show_days_before: Mapped[int] = mapped_column(Integer, default=1)  # 0-5
    active: Mapped[bool] = mapped_column(Boolean, default=True)
