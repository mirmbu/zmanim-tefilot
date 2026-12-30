"""יצירת המנהל הראשי (או איפוס סיסמה שלו). הרצה: python create_admin.py"""
import getpass

from db import Base, SessionLocal, engine
import models
from models import User
from security import hash_password

Base.metadata.create_all(engine)
db = SessionLocal()

username = input("שם משתמש: ").strip()
existing = db.query(User).filter_by(username=username).first()
if existing:
    print("המשתמש כבר קיים - אפשר להגדיר לו סיסמה חדשה.")
    email = existing.email
else:
    email = input("מייל (לשחזור סיסמה): ").strip().lower()

while True:
    pw = getpass.getpass("סיסמה (לפחות 8 תווים): ")
    if len(pw) < 8:
        print("הסיסמה קצרה מדי.")
        continue
    if pw != getpass.getpass("סיסמה שוב: "):
        print("הסיסמאות לא זהות.")
        continue
    break

if existing:
    existing.password_hash = hash_password(pw)
else:
    first = db.query(User).count() == 0
    db.add(User(username=username, email=email, password_hash=hash_password(pw), is_main=first))
db.commit()
print("בוצע. אפשר להתחבר בכתובת /admin")
