"""בדיקה מהירה מול Hebcal האמיתי (מריצים: python check_hebcal.py).

מדפיסה את הנתונים הגולמיים כדי לוודא שהחיבור עובד ושהשדות כפי שציפינו.
"""
from datetime import date

from hebcal_client import HebcalProvider

p = HebcalProvider(use_cache=False)

items = p.get_calendar(5787)
print("אירועים בשנה:", len(items))
print("הראשון:", items[0])
print("הפרשה הראשונה:", next(i for i in items if i.get("category") == "parashat"))

z = p.get_zmanim(281184, date(2026, 10, 16), date(2026, 10, 17))  # ירושלים
for field in ("sunrise", "sunset", "sofZmanShmaMGA", "sofZmanShma", "tzeit85deg"):
    print(field, z[field])
