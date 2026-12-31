"""נקודת הכניסה של השרת (מריצים: uvicorn main:app --reload).
מחברת את כל החלקים: התחברות (auth), ממשק ניהול (admin_api), מסך תצוגה (display),
ייצוא לאקסל (בקובץ הזה) והגשת תמונות שהועלו."""
from urllib.parse import quote
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import admin_api
import auth
import cities
import display
import models  # noqa: F401  (רישום הטבלאות)
import providers
from admin_api import MONTHS, UPLOAD_DIR
from builder import ScheduleError, build_schedule
from catalog import PRAYERS, ROUND_MINUTES
from db import Base, engine
from excel_export import to_xlsx_bytes
from hebcal_client import HebcalError
from hebrew import hebrew_year_label
from datetime import date

load_dotenv()


# יוצר את הטבלאות במסד הנתונים אם עדיין לא קיימות (לא משנה טבלאות קיימות).
Base.metadata.create_all(engine)
UPLOAD_DIR.mkdir(exist_ok=True)

# האפליקציה עצמה.
app = FastAPI(title="זמני תפילות")
# CORS: מתיר לפרונט בפיתוח (localhost:5173) לפנות לשרת. בפריסה אמיתית מוסיפים כאן את הדומיין.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# חיבור המודולים: התחברות, ניהול, מסך תצוגה.
app.include_router(auth.router)
app.include_router(admin_api.router)
app.include_router(display.router)
# הגשת תמונות שהועלו להודעות בכתובת /uploads.
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")


@app.get("/api/cities")
def list_cities():
    """רשימת כל היישובים לבוחר העיר בפרונט: {geonameid, he, en}."""
    return [{"geonameid": c["geonameid"], "he": c.get("he"), "en": c.get("en")} for c in cities.all_cities()]


# ---------- ייצוא לאקסל (המסך הראשון) ----------
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

class PrayerIn(BaseModel):
    """הגדרת תפילה אחת בבקשת ייצוא לאקסל: סוג, נקודת ייחוס, שם עמודה, דקות לפני/אחרי."""
    type: str
    anchor: str
    name: str = ""
    before: int = Field(default=0, ge=0, le=720)
    after: int = Field(default=0, ge=0, le=720)


class ExportIn(BaseModel):
    """גוף בקשת ייצוא לאקסל: יישוב (geonameid), שנה עברית ורשימת תפילות."""
    geonameid: int
    hebrew_year: int = Field(ge=5700, le=6000)
    prayers: list[PrayerIn] = Field(min_length=1)


@app.get("/api/options")
def options():
    """נתוני עזר למסך הייצוא: השנים הזמינות והתפילות עם נקודות הייחוס (מתוך catalog.py)."""
    today = date.today()
    first = today.year + (3761 if today.month >= 9 else 3760)  # שנה עברית נוכחית (בערך)
    return {
        "years": [{"value": y, "label": hebrew_year_label(y)} for y in range(first, first + 4)],
        "prayers": [
            {"id": p["id"], "name": p["name"], "anchors": [{"id": a["id"], "label": a["label"]} for a in p["anchors"]]}
            for p in PRAYERS
        ],
        "round_minutes": ROUND_MINUTES,
    }


@app.post("/api/export")
def export(data: ExportIn):
    """מייצרת את קובץ האקסל (build_schedule + to_xlsx_bytes) ומחזירה אותו להורדה.
    שגיאת נתונים -> 400, תקלה מול Hebcal -> 502.
    """
    try:
        city, specs, rows = build_schedule(
            data.geonameid, data.hebrew_year, [p.model_dump() for p in data.prayers], providers.provider
        )
    except ScheduleError as e:
        raise HTTPException(400, str(e))
    except HebcalError as e:
        raise HTTPException(502, str(e))

    content = to_xlsx_bytes(city, data.hebrew_year, specs, rows)
    filename = f"זמני תפילות {hebrew_year_label(data.hebrew_year)} - {city['name']}.xlsx"
    return Response(
        content=content,
        media_type=XLSX,
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"},
    )
