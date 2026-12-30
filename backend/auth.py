"""התחברות והרשאות: כניסה ויציאה (עוגיית session), שחזור סיסמה במייל, והתלויות current_user / main_user
שמגבילות נקודות קצה למשתמשים מחוברים או למנהל הראשי."""
import os
import time
from datetime import datetime, timedelta

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from db import get_db
from mailer import send_email
from models import PasswordReset, SessionToken, User
from security import hash_password, hash_token, new_token, verify_password

router = APIRouter(prefix="/api/auth", tags=["auth"])

# שם עוגיית ההתחברות בדפדפן.
COOKIE = "session"
# כמה ימים ההתחברות תקפה.
SESSION_DAYS = 14
# כמה דקות קישור שחזור סיסמה תקף.
RESET_MINUTES = 60
# מספר המשתמשים המקסימלי במערכת (כולל המנהל הראשי).
MAX_USERS = 7
# ניסיונות התחברות כושלים בזיכרון: (IP, שם משתמש) -> רשימת זמנים.
_failures = {}  # (ip, username) -> [timestamps]


# ---------- תלויות ----------
def current_user(session: str | None = Cookie(default=None), db: Session = Depends(get_db)):
    """תלות FastAPI: מזהה את המשתמש לפי עוגיית session. מחזירה 401 אם לא מחובר, אם ההתחברות פגה
    או אם המשתמש מושבת. מוסיפים אותה ל-endpoint (Depends) כדי לדרוש התחברות.
    """
    if not session:
        raise HTTPException(401, "לא מחובר")
    row = db.query(SessionToken).filter_by(token_hash=hash_token(session)).first()
    if not row or row.expires_at < datetime.now():
        raise HTTPException(401, "ההתחברות פגה, יש להתחבר מחדש")
    user = db.get(User, row.user_id)
    if not user or not user.is_active:
        raise HTTPException(401, "המשתמש אינו פעיל")
    return user


def main_user(user: User = Depends(current_user)):
    """תלות FastAPI: כמו current_user, אבל רק למנהל הראשי. גבאי רגיל מקבל 403."""
    if not user.is_main:
        raise HTTPException(403, "פעולה זו מותרת למנהל הראשי בלבד")
    return user


def user_out(u):
    """ממיר משתמש לצורה בטוחה להחזרה ללקוח (בלי hash של הסיסמה)."""
    return {"id": u.id, "username": u.username, "email": u.email, "is_main": u.is_main, "is_active": u.is_active}


# ---------- נקודות קצה ----------
class LoginIn(BaseModel):
    """גוף בקשת התחברות: שם משתמש וסיסמה."""
    username: str
    password: str


def _throttled(key):
    """מגבלת ניסיונות התחברות: מחזירה True אם היו 8 ניסיונות כושלים או יותר ב-15 הדקות האחרונות
    עבור אותו IP ושם משתמש. נשמר בזיכרון בלבד (מתאפס כשהשרת מופעל מחדש).
    """
    now = time.time()
    attempts = [t for t in _failures.get(key, []) if now - t < 900]
    _failures[key] = attempts
    return len(attempts) >= 8


@router.post("/login")
def login(data: LoginIn, request: Request, response: Response, db: Session = Depends(get_db)):
    """מתחבר: בודק שם משתמש וסיסמה, יוצר session במסד הנתונים ושם עוגיית httponly בדפדפן.
    כשלון נרשם לצורך המגבלה ב-_throttled.
    """
    key = (request.client.host if request.client else "?", data.username.lower())
    if _throttled(key):
        raise HTTPException(429, "יותר מדי ניסיונות. נסו שוב בעוד כמה דקות")
    user = db.query(User).filter(User.username == data.username.strip()).first()
    if not user or not user.is_active or not verify_password(data.password, user.password_hash):
        _failures.setdefault(key, []).append(time.time())
        raise HTTPException(401, "שם משתמש או סיסמה שגויים")
    token, token_hash = new_token()
    db.add(SessionToken(token_hash=token_hash, user_id=user.id, expires_at=datetime.now() + timedelta(days=SESSION_DAYS)))
    db.commit()
    response.set_cookie(
        COOKIE, token, max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax",
        secure=os.environ.get("COOKIE_SECURE") == "1",
    )
    return user_out(user)


@router.post("/logout")
def logout(response: Response, session: str | None = Cookie(default=None), db: Session = Depends(get_db)):
    """מתנתק: מוחק את ה-session מהמסד ואת העוגייה מהדפדפן."""
    if session:
        db.query(SessionToken).filter_by(token_hash=hash_token(session)).delete()
        db.commit()
    response.delete_cookie(COOKIE)
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(current_user)):
    """מחזיר את פרטי המשתמש המחובר. הפרונט קורא לזה בטעינה כדי לדעת אם להציג התחברות."""
    return user_out(user)


class ChangePasswordIn(BaseModel):
    """גוף בקשת החלפת סיסמה: הסיסמה הנוכחית והחדשה (לפחות 8 תווים)."""
    old_password: str
    new_password: str = Field(min_length=8)


@router.post("/change-password")
def change_password(data: ChangePasswordIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """מחליף את סיסמת המשתמש המחובר, אחרי אימות הסיסמה הנוכחית."""
    if not verify_password(data.old_password, user.password_hash):
        raise HTTPException(400, "הסיסמה הנוכחית שגויה")
    user.password_hash = hash_password(data.new_password)
    db.commit()
    return {"ok": True}


class ForgotIn(BaseModel):
    """גוף בקשת שחזור סיסמה: כתובת המייל."""
    email: str


@router.post("/forgot")
def forgot(data: ForgotIn, db: Session = Depends(get_db)):
    """תמיד מחזיר הצלחה, כדי לא לחשוף אילו מיילים קיימים."""
    user = db.query(User).filter(User.email == data.email.strip().lower(), User.is_active == True).first()  # noqa: E712
    if user:
        token, token_hash = new_token()
        db.add(PasswordReset(token_hash=token_hash, user_id=user.id, expires_at=datetime.now() + timedelta(minutes=RESET_MINUTES)))
        db.commit()
        base = os.environ.get("PUBLIC_URL", "http://localhost:5173").rstrip("/")
        send_email(
            user.email,
            "איפוס סיסמה - מערכת זמני תפילות",
            f"שלום {user.username},\n\nלאיפוס הסיסמה היכנס לקישור (תקף לשעה):\n{base}/admin/reset?token={token}\n\nאם לא ביקשת איפוס - אפשר להתעלם מהמייל.",
        )
    return {"ok": True}


class ResetIn(BaseModel):
    """גוף בקשת איפוס סיסמה: האסימון מהקישור שנשלח במייל והסיסמה החדשה."""
    token: str
    new_password: str = Field(min_length=8)


@router.post("/reset")
def reset(data: ResetIn, db: Session = Depends(get_db)):
    """מאפס סיסמה לפי אסימון (תקף לשעה ולשימוש אחד), ומנתק את כל ההתחברויות הקיימות של המשתמש."""
    row = db.query(PasswordReset).filter_by(token_hash=hash_token(data.token)).first()
    if not row or row.used or row.expires_at < datetime.now():
        raise HTTPException(400, "הקישור לא תקף או שפג תוקפו")
    user = db.get(User, row.user_id)
    user.password_hash = hash_password(data.new_password)
    row.used = True
    db.query(SessionToken).filter_by(user_id=user.id).delete()  # מנתק התחברויות קיימות
    db.commit()
    return {"ok": True}
