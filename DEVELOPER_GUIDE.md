# מדריך למפתח

כל פונקציה, מחלקה ורכיב בפרויקט מתועדים בהערה בעברית ממש מעליהם (בפייתון: docstring מתחת לשורת ההגדרה,
בפרונט: הערה `//` מעל). המדריך הזה נותן את התמונה הגדולה ומתכונים לשינויים נפוצים.

## מפת הפרויקט

    backend/                      השרת (Python, FastAPI)
      main.py                     נקודת הכניסה: מחבר הכל + ייצוא לאקסל
      auth.py                     כניסה, התנתקות, שחזור סיסמה, הרשאות (current_user / main_user)
      admin_api.py                כל ממשק הניהול: מניינים, הודעות, שמחות, תוספות, הגדרות, משתמשים, העלאת תמונות
      display.py                  בניית המידע למסך התצוגה (GET /api/display) + כללי מעבר יום
      rules.py                    תאריכים עבריים וכללי סינון (ימים / תקופה / ראש חודש)
      models.py, db.py            טבלאות מסד הנתונים והחיבור אליו
      settings_service.py         הגדרות כלליות וברירות המחדל שלהן
      anchors.py                  זמני היום: מה מוצג במסך ומה אפשר לבחור כנקודת ייחוס
      catalog.py                  תפילות ונקודות ייחוס בייצוא לאקסל + עיגול (ROUND_MINUTES)
      builder.py, excel_export.py חישוב הלו"ז השנתי ויצירת קובץ האקסל
      hebcal_client.py            הפנייה היחידה לאתר חיצוני (Hebcal) + שמירת תוצאות ב-cache
      zmanim_service.py           זמני יום לתאריך בודד (חלון חודשי)
      cities.py, cities_il.json   רשימת היישובים (נבנית ע"י build_cities.py)
      hebrew.py                   גימטריה, שנה עברית, תאריך עברי
      security.py, mailer.py      סיסמאות/אסימונים ושליחת מייל
      create_admin.py, seed_demo.py, build_cities.py, check_hebcal.py   סקריפטים להרצה ידנית
      test_*.py, fakes.py         בדיקות אוטומטיות ונתונים מדומים

    frontend/src/                 הפרונט (React)
      main.jsx                    הכתובות: / ייצוא, /display תצוגה, /admin ניהול
      theme.css                   צבעים וגופנים לכל המערכת
      shared/                     api.js (קריאות לשרת), CityPicker (בוחר יישוב)
      export/                     מסך הייצוא לאקסל
      display/                    מסך התצוגה לבית הכנסת (Display.jsx + display.css)
      admin/                      ממשק הניהול: AdminApp, AuthPages, CrudTab, ui.jsx, ולשונית לכל נושא

## איך זה עובד

- **מסך התצוגה:** הדפדפן שואל `/api/display` כל דקה. `display.build_display` מחשבת הכל: זמני היום ותוספות לפי היום
  העברי (מתחלף בשקיעה), זמני תפילות / הודעות / שמחות לפי היום האזרחי (מתחלף בחצות). `Display.jsx` רק מציג.
- **ניהול:** כל לשונית היא `CrudTab` כללי שמדבר עם נקודות קצה שנוצרו ב-`admin_api.make_crud`.
- **זמנים:** רק `hebcal_client.py` פונה לאינטרנט. תוצאות נשמרות ב-`backend/cache`. כשהאתר לא זמין המסך ממשיך לעבוד
  עם מה שיש (זמנים קבועים, הודעות, שמחות).

## מתכונים לשינויים נפוצים

**לשנות צבעים או גופן:** `frontend/src/theme.css` (משתנים בראש הקובץ). לגופן חדש: להתקין חבילת `@fontsource/...`,
לייבא ב-`main.jsx` ולעדכן `--serif` / `--sans`.

**להחליף לוגו:** להחליף את `frontend/public/logo.png`. גודל הלוגו במסך: `.hd-logo` ב-`display.css`.

**להסיר או להוסיף זמן יום בפאנל "זמני היום":** `ZMAN_ROWS` ב-`anchors.py`. שורה = (כותרת, [(שדה Hebcal, תווית שיטה)]).

**להוסיף זמן יום שאפשר לבחור כנקודת ייחוס למניין או לצאת שבת:** להוסיף שורה ל-`ANCHORS` ב-`anchors.py`
(מזהה, תווית, שם שדה Hebcal). הוא יופיע אוטומטית בטפסים.

**לשנות שיטת עיגול:**
- זמני תפילות (מעוגלים למטה ל-5 דקות): `ROUND_MINUTES` ב-`catalog.py`.
- זמני היום במסך: `_nearest_min` / `_fmt` ב-`display.py`. הדלקת נרות: `_floor_min`, צאת שבת: `_ceil_min`.

**להוסיף יישוב שחסר או לתקן שם בעברית:** ליצור `backend/cities_he_overrides.json` בצורה `{"281184": "ירושלים"}`
ולהריץ `python build_cities.py`. אפשר גם לערוך ישירות את `cities_il.json`.

**להוסיף סוג תפילה לייצוא לאקסל או נקודת ייחוס לתפילה כזו:** `PRAYERS` ב-`catalog.py`.

**להוסיף סוג תפילה לטופס המניינים (למשל "מוסף"):** `PRAYER_KINDS` ו-`KIND_ORDER` ב-`anchors.py`
וגם ב-`PrayerTimeIn.kind` (`Literal[...]`) ב-`admin_api.py`.

**לשנות רוחב או גובה של אזור במסך:** `display.css`. `.stage` (גבהים: כותרת | תפילות | מרכז | שמחות, הסכום 1080)
ו-`.main` (רוחבי העמודות).

**לשנות כללי מעבר יום (למשל מעבר בצאת הכוכבים במקום בשקיעה):** `build_display` ב-`display.py`,
בבלוק "יום אפקטיבי" (השוואה ל-`sunset`).

**להוסיף שדה לשמחה (למשל טלפון):**
1. `models.py` - עמודה ב-`Simcha`.
2. `admin_api.py` - שדה ב-`SimchaIn`.
3. `admin/SimchasTab.jsx` - שדה ב-`blank` ובטופס (ובעמודה בטבלה אם רוצים).
4. `display.py` - להוסיף לתוצאה של השמחות ב-`build_display`.
5. `display/Display.jsx` (`SimchasBar`) - להציג.
6. מסד נתונים קיים לא מתעדכן לבד, ראו "שינוי טבלה" למטה.

**להוסיף הגדרה כללית:** ברירת מחדל ב-`settings_service.DEFAULTS`, שדה ב-`SettingsIn` (`admin_api.py`), שדה ב-`SettingsTab.jsx`,
ואז להשתמש בה (למשל ב-`display.py`: `s["שם_ההגדרה"]`).

**להוסיף סוג סינון חדש למניינים ולתוספות (למשל "חול המועד"):** שדה ב-`RuleMixin` (`models.py`), ב-`RuleIn` (`admin_api.py`),
לוגיקה ב-`rules.matches`, ובלוק `RuleFilter` ב-`admin/ui.jsx` (ותקציר ב-`ruleSummary`).

**להוסיף לשונית ניהול חדשה:** ליצור `XxxTab.jsx` בהשראת `SimchasTab.jsx` (משתמש ב-`CrudTab`), להוסיף ל-`tabs` ול-`<Route>`
ב-`AdminApp.jsx`, ובשרת: טבלה ב-`models.py` וקריאה ל-`make_crud` ב-`admin_api.py`.

**להחליף את מקור זמני היום:** ליצור מחלקה עם שלוש הפונקציות של `HebcalProvider` (`get_calendar`, `get_calendar_full`, `get_zmanim`)
והחזרת אותו מבנה נתונים, ולהחליף את `provider` ב-`providers.py`. אין צורך לגעת בשאר הקוד.

**לשנות טבלה קיימת במסד הנתונים:** `create_all` יוצר טבלאות חדשות בלבד ולא משנה קיימות.
האפשרויות: לגבות ולמחוק את `synagogue.db` (הנתונים יימחקו ויש להזין מחדש), או להשתמש בכלי מיגרציות כמו Alembic.

## בדיקות

    cd backend
    python test_logic.py        # ייצוא לאקסל
    python test_display.py      # מסך תצוגה, סינון, התחברות והרשאות

מומלץ להריץ אחרי כל שינוי בשרת. הבדיקות משתמשות ב-`fakes.py` (בלי אינטרנט) ובמסד נתונים זמני, ולא נוגעות בנתונים האמיתיים.
