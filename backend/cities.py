"""רשימת היישובים (cities_il.json). מרחיבים אותה עם build_cities.py."""
import json
from pathlib import Path

_PATH = Path(__file__).parent / "cities_il.json"
_cache = {"mtime": None, "list": [], "by_id": {}}


def _load():
    """טוען את cities_il.json למטמון בזיכרון, ומרענן אותו אוטומטית כשהקובץ משתנה
    (למשל אחרי הרצת build_cities.py), בלי צורך להפעיל מחדש את השרת.
    """
    mtime = _PATH.stat().st_mtime
    if _cache["mtime"] != mtime:
        data = json.loads(_PATH.read_text(encoding="utf-8"))
        _cache.update(mtime=mtime, list=data, by_id={c["geonameid"]: c for c in data})
    return _cache


def all_cities():
    """מחזיר את כל היישובים: רשימה של {geonameid, he, en}."""
    return _load()["list"]


def get_city(geonameid):
    """מחזיר {geonameid, name} של יישוב לפי המזהה (שם בעברית, ואם אין - באנגלית), או None אם לא קיים."""
    c = _load()["by_id"].get(geonameid)
    if not c:
        return None
    return {"geonameid": c["geonameid"], "name": c.get("he") or c.get("en") or str(geonameid)}
