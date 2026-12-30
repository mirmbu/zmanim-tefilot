"""חיבור למסד הנתונים. כתובת ה-DB נקבעת במשתנה הסביבה DATABASE_URL.
ברירת המחדל: קובץ SQLite בשם synagogue.db לצד הקוד. למעבר ל-PostgreSQL מספיק לשנות את הכתובת."""
import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

# ברירת מחדל: קובץ SQLite מקומי.
DEFAULT_URL = f"sqlite:///{Path(__file__).parent / 'synagogue.db'}"
DATABASE_URL = os.environ.get("DATABASE_URL", DEFAULT_URL)

# ה-engine הוא החיבור עצמו. check_same_thread נדרש ל-SQLite בלבד.
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
)
# מפעל ליצירת sessions (שיחות קצרות עם ה-DB).
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """מחלקת הבסיס שכל טבלאות ה-DB יורשות ממנה (models.py)."""
    pass


def get_db():
    """תלות FastAPI: פותחת חיבור למסד הנתונים לכל בקשה וסוגרת אותו בסיומה."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
