"""נקודת הכניסה של השרת (מריצים: uvicorn main:app --reload).
מחברת את כל החלקים: התחברות (auth), ממשק ניהול (admin_api), מסך תצוגה (display),"""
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
    