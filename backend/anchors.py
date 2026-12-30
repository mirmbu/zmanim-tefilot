"""נקודות ייחוס לזמני תפילה יחסיים, ותצוגת זמני היום."""

# זמני יום שאפשר להשתמש בהם כנקודת ייחוס למניין יחסי ולצאת שבת.
# להוספת זמן יום: להוסיף שורה (id ייחודי, תווית בעברית, שם השדה של Hebcal).
ANCHORS = [
    {"id": "alot", "label": "עלות השחר", "field": "alotHaShachar"},
    {"id": "misheyakir", "label": "הנחת תפילין", "field": "misheyakir"},
    {"id": "netz", "label": "הנץ החמה", "field": "sunrise"},
    {"id": "shma_mga", "label": 'סוף זמן ק"ש (מג"א)', "field": "sofZmanShmaMGA"},
    {"id": "shma_gra", "label": 'סוף זמן ק"ש (גר"א)', "field": "sofZmanShma"},
    {"id": "tfila_mga", "label": 'סוף זמן תפילה (מג"א)', "field": "sofZmanTfillaMGA"},
    {"id": "tfila_gra", "label": 'סוף זמן תפילה (גר"א)', "field": "sofZmanTfilla"},
    {"id": "chatzot", "label": "חצות היום", "field": "chatzot"},
    {"id": "mincha_gedola", "label": "מנחה גדולה", "field": "minchaGedola"},
    {"id": "mincha_ketana", "label": "מנחה קטנה", "field": "minchaKetana"},
    {"id": "plag", "label": "פלג המנחה", "field": "plagHaMincha"},
    {"id": "shaa_asirit_gra", "label": 'שעה עשירית (גר"א)', "field": "shaaAsiritGRA"},
    {"id": "shaa_asirit_mga72", "label": 'שעה עשירית (מג"א 72 דקות)', "field": "shaaAsiritMGA72"},
    {"id": "shaa_asirit_mga161", "label": 'שעה עשירית (מג"א 16.1°)', "field": "shaaAsiritMGA161"},
    {"id": "sunset", "label": "שקיעה", "field": "sunset"},
    {"id": "tzeit7083", "label": "צאת הכוכבים (7.083°)", "field": "tzeit7083deg"},
    {"id": "tzeit85", "label": "צאת הכוכבים (8.5°)", "field": "tzeit85deg"},
    {"id": "tzeit42", "label": "צאת הכוכבים (42 דקות)", "field": "tzeit42min"},
    {"id": "tzeit50", "label": "צאת הכוכבים (50 דקות)", "field": "tzeit50min"},
    {"id": "tzeit72", "label": "צאת הכוכבים (72 דקות)", "field": "tzeit72min"},
]
ANCHOR_BY_ID = {a["id"]: a for a in ANCHORS}

# שורות ב"זמני היום": (כותרת, [(שדה ב-Hebcal, תווית שיטה)])
ZMAN_ROWS = [
    ("עלות השחר", [("alotHaShachar", "")]),
    ("הנחת תפילין", [("misheyakir", ""), ("misheyakirMachmir", "לחומרא")]),
    ("הנץ החמה", [("sunrise", "")]),
    ('סוף זמן ק"ש', [("sofZmanShmaMGA", 'מג"א'), ("sofZmanShma", 'גר"א')]),
    ("סוף זמן תפילה", [("sofZmanTfillaMGA", 'מג"א'), ("sofZmanTfilla", 'גר"א')]),
    ("חצות היום", [("chatzot", "")]),
    ("מנחה גדולה", [("minchaGedola", "")]),
    ("מנחה קטנה", [("minchaKetana", "")]),
    ("פלג המנחה", [("plagHaMincha", "")]),
    # שעה עשירית = תחילת השעה העשירית (9 שעות זמניות). מחושבת ב-zmanim_service._add_derived
    ("שעה עשירית", [("shaaAsiritGRA", 'גר"א'), ("shaaAsiritMGA72", 'מג"א 72'), ("shaaAsiritMGA161", 'מג"א 16.1°')]),
    ("שקיעה", [("sunset", "")]),
    (
        "צאת הכוכבים",
        [
            ("tzeit7083deg", "7.083°"),
            ("tzeit85deg", "8.5°"),
            ("tzeit42min", "42 דק׳"),
            ("tzeit50min", "50 דק׳"),
            ("tzeit72min", "72 דק׳"),
        ],
    ),
]

# סוגי תפילה לבחירה בטופס מניין. שינוי כאן משפיע גם על סדר ההצגה (KIND_ORDER).
PRAYER_KINDS = [
    {"id": "shacharit", "label": "שחרית"},
    {"id": "mincha", "label": "מנחה"},
    {"id": "maariv", "label": "מעריב"},
    {"id": "other", "label": "אחר"},
]
# סדר הקבוצות במסך: שחרית, מנחה, מעריב, אחר.
KIND_ORDER = {"shacharit": 0, "mincha": 1, "maariv": 2, "other": 3}

# התפילות שאפשר לשייך אליהן תוספת. להוספת תפילה (למשל ליל שבת) - להוסיף כאן.
TOSAFA_PRAYERS = [
    {"id": "shacharit", "label": "שחרית"},
    {"id": "musaf", "label": "מוסף"},
    {"id": "mincha", "label": "מנחה"},
    {"id": "maariv", "label": "מעריב"},
]
TOSAFA_LABEL = {p["id"]: p["label"] for p in TOSAFA_PRAYERS}
