"""בונה את cities_il.json: כל היישובים בישראל ש-Hebcal תומך בהם, עם שמות בעברית.

הרצה (דורש אינטרנט):   python build_cities.py

מקור: GeoNames (cities1000 הוא בדיוק הרשימה ש-Hebcal מקבל).
שמות בעברית נלקחים מקובץ השמות החלופיים של ישראל. אפשר לתקן שמות ידנית
בקובץ cities_he_overrides.json, בצורה: {"281184": "ירושלים"}
"""
import io
import json
import zipfile
from pathlib import Path

try:
    import truststore

    truststore.inject_into_ssl()
except ImportError:
    pass
import requests

BASE = "https://download.geonames.org/export/dump/"
HERE = Path(__file__).parent


def fetch_zip(name):
    """מוריד קובץ zip מ-GeoNames ומחזיר אותו כ-ZipFile בזיכרון (בלי לשמור לדיסק)."""
    print("מוריד", name, "...")
    r = requests.get(BASE + name, timeout=180)
    r.raise_for_status()
    return zipfile.ZipFile(io.BytesIO(r.content))


def main():
    """בונה את cities_il.json:
    1. קורא את cities1000 ומשאיר רק יישובים בישראל.
    2. מוסיף שמות בעברית מקובץ השמות החלופיים (אם ההורדה נכשלה, היישובים יוצגו באנגלית).
    3. מחיל תיקוני שמות ידניים מ-cities_he_overrides.json.
    4. שומר ממוין לפי גודל האוכלוסייה.
    """
    cities = {}
    with fetch_zip("cities1000.zip") as z, z.open("cities1000.txt") as f:
        for line in io.TextIOWrapper(f, encoding="utf-8"):
            p = line.rstrip("\n").split("\t")
            if len(p) < 15 or p[8] != "IL" or p[6] != "P":
                continue
            gid = int(p[0])
            cities[gid] = {"geonameid": gid, "en": p[1], "he": None, "population": int(p[14] or 0)}
    print("יישובים בישראל:", len(cities))

    try:
        with fetch_zip("alternatenames/IL.zip") as z, z.open("IL.txt") as f:
            best = {}
            for line in io.TextIOWrapper(f, encoding="utf-8"):
                p = line.rstrip("\n").split("\t")
                if len(p) < 5 or p[2] != "he":
                    continue
                gid = int(p[1])
                if gid not in cities:
                    continue
                score = (p[4] == "1", p[5] != "1")  # מועדף, לא קיצור
                if gid not in best or score > best[gid][0]:
                    best[gid] = (score, p[3].strip())
            for gid, (_, name) in best.items():
                cities[gid]["he"] = name
    except Exception as e:
        print("אזהרה: לא הצלחתי להוריד שמות בעברית:", e)

    overrides = HERE / "cities_he_overrides.json"
    if overrides.exists():
        for gid, name in json.loads(overrides.read_text(encoding="utf-8")).items():
            if int(gid) in cities:
                cities[int(gid)]["he"] = name

    result = sorted(cities.values(), key=lambda c: -c["population"])
    for c in result:
        c.pop("population")
    (HERE / "cities_il.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    missing = sum(1 for c in result if not c["he"])
    print(f"נשמר cities_il.json: {len(result)} יישובים, {missing} בלי שם בעברית (יוצגו באנגלית).")


if __name__ == "__main__":
    main()
