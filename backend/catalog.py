"""הגדרות קבועות: ערים, תפילות ונקודות ייחוס.

כדי להוסיף עיר או נקודת ייחוס חדשה (למשל אופציה נוספת לצאת הכוכבים) -
מוסיפים כאן שורה, והפרונט והאקסל יקלטו אותה אוטומטית.
שמות השדות ("field") הם השמות של Hebcal Zmanim API.
"""

# עיגול כלפי מטה לכמה דקות (5 = 5:43 -> 5:40)
ROUND_MINUTES = 5

# day_offset: מאיזה יום לוקחים את הזמן ביחס לשבת (-1 = יום שישי)
PRAYERS = [
    {
        "id": "friday_night",
        "name": "מעריב ליל שבת",
        "day_offset": -1,
        "anchors": [
            {"id": "plag", "label": "פלג המנחה", "field": "plagHaMincha"},
            {"id": "sunset", "label": "שקיעה", "field": "sunset"},
            {"id": "tzeit85", "label": "צאת הכוכבים (8.5°)", "field": "tzeit85deg"},
        ],
    },
    {
        "id": "shacharit",
        "name": "שחרית",
        "day_offset": 0,
        "anchors": [
            {"id": "netz", "label": "הנץ", "field": "sunrise"},
            {"id": "shma_mga", "label": 'סזק"ש מג"א', "field": "sofZmanShmaMGA"},
            {"id": "shma_gra", "label": 'סזק"ש הגר"א', "field": "sofZmanShma"},
        ],
    },
    {
        "id": "mincha",
        "name": "מנחה",
        "day_offset": 0,
        "anchors": [
            {"id": "sunset", "label": "שקיעה", "field": "sunset"},
            {"id": "mincha_gedola", "label": "מנחה גדולה", "field": "minchaGedola"},
            {"id": "mincha_ketana", "label": "מנחה קטנה", "field": "minchaKetana"},
            {"id": "plag", "label": "פלג המנחה", "field": "plagHaMincha"},
        ],
    },
    {
        "id": "motzash",
        "name": "מעריב מוצאי שבת",
        "day_offset": 0,
        "anchors": [
            {"id": "sunset", "label": "שקיעה", "field": "sunset"},
            {"id": "tzeit7083", "label": "צאת הכוכבים (7.083°)", "field": "tzeit7083deg"},
            {"id": "tzeit85", "label": "צאת הכוכבים (8.5°)", "field": "tzeit85deg"},
            {"id": "tzeit72", "label": "צאת הכוכבים (72 דקות, ר\"ת)", "field": "tzeit72min"},
        ],
    },
]


def get_prayer(prayer_id):
    """מחזיר את הגדרת התפילה לפי המזהה שלה (PRAYERS), או None אם לא קיימת."""
    for p in PRAYERS:
        if p["id"] == prayer_id:
            return p
    return None


def get_anchor(prayer, anchor_id):
    """מחזיר את נקודת הייחוס (זמן יום) לפי מזהה מתוך תפילה נתונה, או None אם לא שייכת לה."""
    for a in prayer["anchors"]:
        if a["id"] == anchor_id:
            return a
    return None
