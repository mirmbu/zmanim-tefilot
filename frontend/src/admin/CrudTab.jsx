import { useEffect, useState } from "react";
import { api } from "../shared/api";
import { Modal } from "./ui";

// לשונית ניהול כללית: רשימה בטבלה + הוספה / עריכה / מחיקה / הפעלה בחלון.
// כל לשונית (מניינים, הודעות, שמחות, תוספות) משתמשת בה ומגדירה רק:
//   endpoint  - כתובת ה-API,   blank()  - פריט חדש ריק,   Form - רכיב הטופס,
//   columns   - עמודות הטבלה,  fromServer/toPayload - המרות בין הפורמט בשרת לפורמט בטופס,
//   itemName/plural/addLabel - ניסוחים בעברית.
// להוספת לשונית חדשה: להעתיק אחת הלשוניות הקיימות ולהתאים.
export default function CrudTab({
  title, hint, endpoint, blank, fromServer = (x) => x, toPayload = (x) => x,
  columns, Form, addLabel = "הוספה", itemName = "פריט", plural = "פריטים",
}) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null);
  const [formError, setFormError] = useState("");
  const [saving, setSaving] = useState(false);

  // טוענת את הרשימה מהשרת.
  const load = () => api.get(endpoint).then(setItems).catch((e) => setError(e.message));
  useEffect(() => { load(); }, [endpoint]);

  // שומרת את הפריט שבטופס: עדכון (PUT) אם יש id, אחרת יצירה (POST). שגיאה מהשרת מוצגת בחלון.
  const save = async () => {
    setFormError(""); setSaving(true);
    try {
      const payload = toPayload(editing);
      if (editing.id) await api.put(`${endpoint}/${editing.id}`, payload);
      else await api.post(endpoint, payload);
      setEditing(null);
      await load();
    } catch (e) { setFormError(e.message); } finally { setSaving(false); }
  };

  // מוחקת פריט אחרי אישור.
  const remove = async (item) => {
    if (!window.confirm(`למחוק את ה${itemName}?`)) return;
    try { await api.del(`${endpoint}/${item.id}`); await load(); } catch (e) { setError(e.message); }
  };

  // מפעילה/מכבה פריט ישירות מהטבלה, בלי לפתוח את הטופס.
  const toggleActive = async (item) => {
    try { await api.put(`${endpoint}/${item.id}`, toPayload(fromServer({ ...item, active: !item.active }))); await load(); }
    catch (e) { setError(e.message); }
  };

  return (
    <section className="card">
      <div className="card-head">
        <div><h2>{title}</h2>{hint && <p className="hint">{hint}</p>}</div>
        <button className="btn primary" onClick={() => { setFormError(""); setEditing(fromServer(blank())); }}>+ {addLabel}</button>
      </div>
      {error && <p className="err">{error}</p>}
      {items === null ? <p className="muted">טוען...</p> : items.length === 0 ? (
        <p className="empty-note">עדיין אין {plural}. אפשר להוסיף עם הכפתור למעלה.</p>
      ) : (
        <div className="tbl-wrap">
          <table className="tbl">
            <thead><tr>{columns.map((c) => <th key={c.head}>{c.head}</th>)}<th>פעיל</th><th /></tr></thead>
            <tbody>
              {items.map((it) => (
                <tr key={it.id} className={it.active ? "" : "off"}>
                  {columns.map((c) => <td key={c.head}>{c.cell(it)}</td>)}
                  <td><input type="checkbox" checked={it.active} onChange={() => toggleActive(it)} aria-label="פעיל" /></td>
                  <td className="acts">
                    <button className="btn ghost" onClick={() => { setFormError(""); setEditing(fromServer(it)); }}>עריכה</button>
                    <button className="btn danger" onClick={() => remove(it)}>מחיקה</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {editing && (
        <Modal
          title={editing.id ? `עריכת ${itemName}` : `${addLabel}`}
          onClose={() => setEditing(null)}
          footer={<>
            {formError && <span className="err grow">{formError}</span>}
            <button className="btn ghost" onClick={() => setEditing(null)}>ביטול</button>
            <button className="btn primary" disabled={saving} onClick={save}>{saving ? "שומר..." : "שמירה"}</button>
          </>}
        >
          <Form item={editing} set={(patch) => setEditing((e) => ({ ...e, ...patch }))} />
        </Modal>
      )}
    </section>
  );
}
