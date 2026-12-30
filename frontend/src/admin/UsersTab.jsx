import { useEffect, useState } from "react";
import { api } from "../shared/api";
import { Field, Modal, useMeta } from "./ui";

// לשונית המשתמשים (מנהל ראשי): רשימה, יצירה (עד המגבלה), סיסמה חדשה, השבתה ומחיקה, והחלפת הסיסמה האישית.
export default function UsersTab() {
  const meta = useMeta();
  const [users, setUsers] = useState(null);
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(null);
  const [pwFor, setPwFor] = useState(null);
  const [formError, setFormError] = useState("");

  // טוענת את רשימת המשתמשים.
  const load = () => api.get("/api/admin/users").then(setUsers).catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  // מריצה פעולה על משתמש (יצירה, עדכון, מחיקה), סוגרת את החלון ומרעננת את הרשימה; שגיאה מוצגת.
  const run = async (fn, close) => {
    setFormError("");
    try { await fn(); close && close(); await load(); } catch (e) { setFormError(e.message); setError(e.message); }
  };

  return (
    <>
      <section className="card">
        <div className="card-head">
          <div><h2>משתמשים</h2><p className="hint">עד {meta.max_users} משתמשים. גבאים יכולים לערוך זמני תפילות, הודעות, שמחות, תוספות בתפילה והגדרות. משתמשים למנהל הראשי בלבד.</p></div>
          <button className="btn primary" disabled={users && users.length >= meta.max_users} onClick={() => { setFormError(""); setAdding({ username: "", email: "", password: "" }); }}>+ משתמש חדש</button>
        </div>
        {error && <p className="err">{error}</p>}
        {users && (
          <div className="tbl-wrap"><table className="tbl">
            <thead><tr><th>שם משתמש</th><th>מייל</th><th>סטטוס</th><th /></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className={u.is_active ? "" : "off"}>
                  <td><b>{u.username}</b>{u.is_main && <span className="badge">מנהל ראשי</span>}</td>
                  <td className="ltr">{u.email}</td>
                  <td>{u.is_active ? "פעיל" : "מושבת"}</td>
                  <td className="acts">
                    <button className="btn ghost" onClick={() => { setFormError(""); setPwFor({ user: u, password: "" }); }}>סיסמה חדשה</button>
                    {!u.is_main && <button className="btn ghost" onClick={() => run(() => api.put(`/api/admin/users/${u.id}`, { is_active: !u.is_active }))}>{u.is_active ? "השבתה" : "הפעלה"}</button>}
                    {!u.is_main && <button className="btn danger" onClick={() => window.confirm(`למחוק את ${u.username}?`) && run(() => api.del(`/api/admin/users/${u.id}`))}>מחיקה</button>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table></div>
        )}
      </section>


      {adding && (
        <Modal title="משתמש חדש" onClose={() => setAdding(null)} footer={<>
          {formError && <span className="err grow">{formError}</span>}
          <button className="btn ghost" onClick={() => setAdding(null)}>ביטול</button>
          <button className="btn primary" onClick={() => run(() => api.post("/api/admin/users", adding), () => setAdding(null))}>יצירה</button></>}>
          <div className="form">
            <Field label="שם משתמש"><input value={adding.username} onChange={(e) => setAdding({ ...adding, username: e.target.value })} /></Field>
            <Field label="מייל (לשחזור סיסמה)"><input type="email" dir="ltr" value={adding.email} onChange={(e) => setAdding({ ...adding, email: e.target.value })} /></Field>
            <Field label="סיסמה ראשונית (8 תווים לפחות)"><input type="text" dir="ltr" value={adding.password} onChange={(e) => setAdding({ ...adding, password: e.target.value })} /></Field>
          </div>
        </Modal>
      )}
      {pwFor && (
        <Modal title={`סיסמה חדשה ל-${pwFor.user.username}`} onClose={() => setPwFor(null)} footer={<>
          {formError && <span className="err grow">{formError}</span>}
          <button className="btn ghost" onClick={() => setPwFor(null)}>ביטול</button>
          <button className="btn primary" onClick={() => run(() => api.put(`/api/admin/users/${pwFor.user.id}`, { password: pwFor.password }), () => setPwFor(null))}>שמירה</button></>}>
          <Field label="סיסמה חדשה (8 תווים לפחות)"><input type="text" dir="ltr" value={pwFor.password} onChange={(e) => setPwFor({ ...pwFor, password: e.target.value })} /></Field>
          <p className="hint">המשתמש יתנתק מכל המכשירים.</p>
        </Modal>
      )}
    </>
  );
}
