import { useRef, useState } from "react";
import { api } from "../shared/api";
import CrudTab from "./CrudTab";
import { Field, Toggle, fmtDT, toInputDT } from "./ui";

// הודעה חדשה ריקה. תואמת ל-AnnouncementIn בשרת.
const blank = () => ({ title: "", body: "", image: null, start_at: null, end_at: null, sort_order: 0, active: true });
// ממירה תאריכי התחלה/סיום לפורמט של שדה datetime-local.
const fromServer = (it) => ({ ...it, start_at: toInputDT(it.start_at), end_at: toInputDT(it.end_at) });
// מסירה id, ושדה זמן ריק נשלח כ-null (ללא הגבלה).
const toPayload = ({ id, ...rest }) => ({ ...rest, start_at: rest.start_at || null, end_at: rest.end_at || null });

// טופס הודעה: כותרת, טקסט, תמונה, זמן התחלה וסיום, סדר והפעלה.
function Form({ item, set }) {
  const fileRef = useRef(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  // בחירת תמונה: מעלה אותה לשרת ושומרת את שם הקובץ בהודעה.
  const pick = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setBusy(true); setErr("");
    try { set({ image: (await api.upload(file)).filename }); } catch (x) { setErr(x.message); } finally { setBusy(false); e.target.value = ""; }
  };
  return (
    <div className="form">
      <Field label="כותרת"><input value={item.title} onChange={(e) => set({ title: e.target.value })} /></Field>
      <Field label="טקסט"><textarea rows={4} value={item.body} onChange={(e) => set({ body: e.target.value })} /></Field>
      <Field label="תמונה (אופציונלי)">
        <div className="upload">
          {item.image && <img src={`/uploads/${item.image}`} alt="" />}
          <input ref={fileRef} type="file" accept="image/png,image/jpeg,image/webp,image/gif" hidden onChange={pick} />
          <button type="button" className="btn ghost" disabled={busy} onClick={() => fileRef.current.click()}>{busy ? "מעלה..." : item.image ? "החלפת תמונה" : "בחירת תמונה"}</button>
          {item.image && <button type="button" className="btn ghost" onClick={() => set({ image: null })}>הסרה</button>}
        </div>
        {err && <span className="err">{err}</span>}
      </Field>
      <div className="row">
        <Field label="תחילת הצגה" hint="ריק = מיד"><input type="datetime-local" value={item.start_at || ""} onChange={(e) => set({ start_at: e.target.value })} /></Field>
        <Field label="סיום הצגה" hint="ריק = ללא הגבלה"><input type="datetime-local" value={item.end_at || ""} onChange={(e) => set({ end_at: e.target.value })} /></Field>
      </div>
      <div className="row">
        <Field label="סדר תצוגה" hint="מספר נמוך מוצג קודם (0 = ראשון)"><input type="number" value={item.sort_order} onChange={(e) => set({ sort_order: Number(e.target.value) })} /></Field>
        <Toggle checked={item.active} onChange={(v) => set({ active: v })} label="פעילה" />
      </div>
    </div>
  );
}

// לשונית ההודעות.
export default function AnnouncementsTab() {
  return (
    <CrudTab
      title="הודעות" itemName="הודעה" plural="הודעות" addLabel="הודעה חדשה"
      hint="מוצגות במרכז המסך. אם יש כמה הודעות פעילות, הן מתחלפות או מוצגות יחד (בהגדרות)."
      endpoint="/api/admin/announcements" blank={blank} fromServer={fromServer} toPayload={toPayload} Form={Form}
      columns={[
        { head: "הודעה", cell: (it) => (
          <div className="ann">{it.image && <img src={`/uploads/${it.image}`} alt="" />}
            <div><b>{it.title || "(ללא כותרת)"}</b><div className="sub clamp">{it.body}</div></div></div>
        ) },
        { head: "זמן הצגה", cell: (it) => <span className="sub">{it.start_at || it.end_at ? `${fmtDT(it.start_at) || "מיד"} – ${fmtDT(it.end_at) || "ללא סיום"}` : "תמיד"}</span> },
      ]}
    />
  );
}
