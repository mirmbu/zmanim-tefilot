import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../shared/api";
import CityPicker from "../shared/CityPicker";
import "./export.css";

// מונה מזהים ייחודיים לשורות התפילות בטופס (לצורך key של React).
let nextId = 1;
// יוצרת שורת תפילה חדשה בטופס, עם ברירות מחדל: סוג התפילה, נקודת הייחוס הראשונה, שם העמודה והדקות ריקות.
const newRow = (prayer) => ({
  id: nextId++, type: prayer.id, anchor: prayer.anchors[0].id,
  name: prayer.name, nameTouched: false, before: "", after: "",
});

// מסך הייצוא לאקסל: בוחרים יישוב ושנה עברית, מגדירים תפילות (סוג, נקודת ייחוס, שם עמודה, דקות לפני/אחרי),
// ולוחצים ייצוא. השרת מחשב כל שבת בשנה ומחזיר קובץ xlsx.
// האפשרויות (תפילות ונקודות ייחוס) מגיעות מהשרת (catalog.py), ולכן שם משנים אותן.
export default function ExportPage() {
  const [options, setOptions] = useState(null);
  const [city, setCity] = useState(281184);
  const [year, setYear] = useState("");
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api.get("/api/options").then((o) => {
      setOptions(o);
      setYear(String(o.years[0].value));
      setRows([newRow(o.prayers[0])]);
    }).catch((e) => setError(e.message));
  }, []);

  if (!options) return <main className="ex-wrap"><div className="ex-card">{error || "טוען..."}</div></main>;

  // מחזירה הגדרת תפילה לפי מזהה.
  const prayerById = (id) => options.prayers.find((p) => p.id === id);
  // מעדכנת שדות בשורת תפילה אחת לפי מזהה השורה.
  const update = (id, patch) => setRows((rs) => rs.map((r) => (r.id === id ? { ...r, ...patch } : r)));
  // החלפת סוג תפילה: מאפסת את נקודת הייחוס לראשונה של התפילה החדשה, ומעדכנת את שם העמודה אם המשתמש לא שינה אותו ידנית.
  const changeType = (row, typeId) => {
    const p = prayerById(typeId);
    update(row.id, { type: typeId, anchor: p.anchors[0].id, ...(row.nameTouched ? {} : { name: p.name }) });
  };

  // שולחת את הנתונים לשרת, מקבלת קובץ אקסל ומורידה אותו לדפדפן.
  const exportExcel = async () => {
    setError(""); setLoading(true);
    try {
      const blob = await api.post("/api/export", {
        geonameid: city,
        hebrew_year: Number(year),
        prayers: rows.map((r) => ({
          type: r.type, anchor: r.anchor, name: r.name.trim(),
          before: Number(r.before) || 0, after: Number(r.after) || 0,
        })),
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "zmanim-tefilot.xlsx"; a.click();
      URL.revokeObjectURL(url);
    } catch (e) { setError(e.message); } finally { setLoading(false); }
  };

  return (
    <main className="ex-wrap">
      <div className="ex-card">
        <h1>זמני תפילות לשבתות</h1>
        <p className="ex-sub">ייצוא שנה עברית שלמה לאקסל</p>

        <div className="ex-top">
          <CityPicker value={city} onChange={(id) => setCity(id)} />
          <label className="ex-field">
            <span>שנה עברית</span>
            <select value={year} onChange={(e) => setYear(e.target.value)}>
              {options.years.map((y) => <option key={y.value} value={y.value}>{y.label}</option>)}
            </select>
          </label>
        </div>

        {rows.map((row) => (
          <div className="ex-prayer" key={row.id}>
            <label className="ex-field"><span>תפילה</span>
              <select value={row.type} onChange={(e) => changeType(row, e.target.value)}>
                {options.prayers.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
            </label>
            <label className="ex-field"><span>נקודת ייחוס</span>
              <select value={row.anchor} onChange={(e) => update(row.id, { anchor: e.target.value })}>
                {prayerById(row.type).anchors.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
              </select>
            </label>
            <label className="ex-field"><span>שם העמודה באקסל</span>
              <input value={row.name} onChange={(e) => update(row.id, { name: e.target.value, nameTouched: true })} />
            </label>
            <label className="ex-field num"><span>לפני (דק׳)</span>
              <input type="number" min="0" value={row.before} onChange={(e) => update(row.id, { before: e.target.value })} />
            </label>
            <label className="ex-field num"><span>אחרי (דק׳)</span>
              <input type="number" min="0" value={row.after} onChange={(e) => update(row.id, { after: e.target.value })} />
            </label>
            <button type="button" className="ex-remove" title="הסר תפילה" disabled={rows.length === 1}
              onClick={() => setRows((rs) => rs.filter((r) => r.id !== row.id))}>×</button>
          </div>
        ))}

        <button type="button" className="ex-add" onClick={() => setRows((rs) => [...rs, newRow(options.prayers[0])])}>+ הוסף תפילה</button>
        {error && <p className="ex-error">{error}</p>}
        <button type="button" className="ex-export" onClick={exportExcel} disabled={loading}>
          {loading ? "מכין קובץ... (יכול לקחת כמה שניות)" : "ייצוא לאקסל"}
        </button>

        <nav className="ex-links">
          <Link to="/display">מסך תצוגה</Link><span>·</span><Link to="/admin">ניהול</Link>
        </nav>
      </div>
    </main>
  );
}
