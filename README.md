# מערכת זמני תפילות

שלושה חלקים באותו פרויקט:

| כתובת | מה זה |
|---|---|
| `/` | ייצוא זמני תפילות לאקסל (שנה עברית שלמה) |
| `/display` | מסך התצוגה לבית הכנסת (ציבורי, מתעדכן לבד כל דקה) |
| `/admin` | ממשק ניהול לגבאים (התחברות) |

## התקנה ראשונה

שרת (טרמינל אחד, בתיקיית backend):

    python -m venv venv
    venv\Scripts\activate            (Mac/Linux: source venv/bin/activate)
    pip install -r requirements.txt
    python build_cities.py           רשימת כל היישובים בישראל בעברית (דורש אינטרנט, פעם אחת)
    python create_admin.py           יצירת המנהל הראשי
    python seed_demo.py              אופציונלי: נתוני דוגמה כדי לראות את המסך
    uvicorn main:app --reload

פרונט (טרמינל שני, בתיקיית frontend):

    npm install
    npm run dev

ואז: http://localhost:5173 (מסך תצוגה: /display, ניהול: /admin)

## מי רואה מה

- **מנהל ראשי:** הכל, כולל תוספות בתפילה, הגדרות ומשתמשים (עד 7).
- **גבאי:** זמני תפילות, הודעות ושמחות.

## שחזור סיסמה במייל

ללא הגדרה, הקישור מודפס בטרמינל של השרת. לשליחה אמיתית מגדירים משתני סביבה
לפני הרצת השרת: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`
וכן `PUBLIC_URL` (הכתובת הציבורית של האתר, לקישור בתוך המייל).

## כללי מעבר יום

- זמני היום ותוספות בתפילה: מתחלפים בשקיעה.
- זמני תפילות, הודעות ושמחות: מתחלפים בחצות.

## בדיקות

    cd backend
    python test_logic.py        ייצוא לאקסל
    python test_display.py      מסך תצוגה, כללי סינון, התחברות והרשאות
    python check_hebcal.py      חיבור אמיתי ל-Hebcal (דורש אינטרנט)

## קבצים חשובים

- backend/catalog.py - תפילות ונקודות ייחוס בייצוא לאקסל
- backend/anchors.py - זמני היום שמוצגים במסך ונקודות הייחוס למניינים
- backend/hebcal_client.py - המקום היחיד שפונה ל-Hebcal (תוצאות נשמרות ב-backend/cache)
- backend/synagogue.db - מסד הנתונים (לגבות!)
- backend/uploads - תמונות להודעות

## לפיתוח ושינויים

כל פונקציה בקוד מתועדת בעברית. מפת הפרויקט ומתכונים לשינויים נפוצים נמצאים ב-`DEVELOPER_GUIDE.md`.
