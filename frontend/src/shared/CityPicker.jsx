import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "./api";
import "./citypicker.css";

// מטמון של רשימת היישובים, כדי לטעון אותה מהשרת פעם אחת בלבד לכל הדפים.
let cache = null;
// טוענת את רשימת היישובים (/api/cities). בכישלון מאפסת את המטמון כדי לנסות שוב.
const loadCities = () => (cache ||= api.get("/api/cities").catch((e) => { cache = null; throw e; }));

// מנרמל לחיפוש: בלי ניקוד, גרשיים, מקפים ורווחים
const norm = (s) =>
  (s || "").toLowerCase().replace(/[\u0591-\u05C7]/g, "").replace(/["'׳״’`\-–\s.,()]/g, "");

// בוחר יישוב עם חיפוש תוך כדי הקלדה (עברית או אנגלית).
// מאפיינים: value = geonameid הנבחר, onChange(geonameid, יישוב) = נקרא בבחירה, label = כותרת השדה.
// משמש בדף הייצוא ובהגדרות.
export default function CityPicker({ value, onChange, label = "עיר (אופק)" }) {
  const [cities, setCities] = useState([]);
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [error, setError] = useState("");
  const boxRef = useRef(null);

  useEffect(() => { loadCities().then(setCities).catch((e) => setError(e.message)); }, []);

  // היישוב הנבחר כרגע (לתצוגה בתיבה כשלא מקלידים).
  const selected = useMemo(() => cities.find((c) => c.geonameid === value), [cities, value]);
  // שם להצגה: עברית, ואם אין - אנגלית.
  const display = (c) => (c ? c.he || c.en : "");

  // התוצאות המסוננות לפי מה שהוקלד: עד 8, ממוינות כך שהתאמה בתחילת השם באה קודם. בלי טקסט - 8 היישובים הגדולים.
  const results = useMemo(() => {
    const q = norm(text);
    if (!q) return cities.slice(0, 8);
    const scored = [];
    for (const c of cities) {
      const names = [norm(c.he), norm(c.en)];
      const idx = Math.min(...names.map((n) => { const i = n.indexOf(q); return i < 0 ? 99 : i; }));
      if (idx < 99) scored.push([idx, c]);
    }
    return scored.sort((a, b) => a[0] - b[0]).slice(0, 8).map((x) => x[1]);
  }, [cities, text]);

  useEffect(() => setActive(0), [text]);
  useEffect(() => {
    // סוגר את הרשימה בלחיצה מחוץ לרכיב.
    const close = (e) => { if (boxRef.current && !boxRef.current.contains(e.target)) setOpen(false); };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  // בחירת יישוב: מעדכנת את ההורה, מנקה את הטקסט וסוגרת את הרשימה.
  const choose = (c) => { onChange(c.geonameid, c); setText(""); setOpen(false); };
  // ניווט במקלדת: חצים לבחירה, Enter לאישור, Escape לסגירה.
  const onKey = (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, results.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    else if (e.key === "Enter" && open && results[active]) { e.preventDefault(); choose(results[active]); }
    else if (e.key === "Escape") setOpen(false);
  };

  return (
    <label className="cityp" ref={boxRef}>
      <span className="cityp-label">{label}</span>
      <input
        type="text"
        value={open ? text : text || display(selected)}
        placeholder="הקלידו שם יישוב בעברית או באנגלית"
        onFocus={() => { setOpen(true); setText(""); }}
        onChange={(e) => { setText(e.target.value); setOpen(true); }}
        onKeyDown={onKey}
      />
      {error && <span className="cityp-error">{error}</span>}
      {open && (
        <ul className="cityp-list">
          {results.length === 0 && <li className="cityp-empty">לא נמצא יישוב</li>}
          {results.map((c, i) => (
            <li
              key={c.geonameid}
              className={i === active ? "on" : ""}
              onMouseDown={(e) => { e.preventDefault(); choose(c); }}
              onMouseEnter={() => setActive(i)}
            >
              <span>{c.he || c.en}</span>
              {c.he && <small>{c.en}</small>}
            </li>
          ))}
        </ul>
      )}
    </label>
  );
}
