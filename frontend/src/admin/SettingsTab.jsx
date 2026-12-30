import { useEffect, useState } from "react";
import { api } from "../shared/api";
import CityPicker from "../shared/CityPicker";
import { Field, useMeta } from "./ui";

// לשונית ההגדרות (מנהל ראשי): שם בית הכנסת, אופק, צורת הצגת הודעות, הצגת זמני מחר, הדלקת נרות וצאת שבת.
// להוספת הגדרה: להוסיף שדה כאן, וגם ב-settings_service.DEFAULTS וב-SettingsIn (admin_api.py).
export default function SettingsTab() {
  const meta = useMeta();
  const [s, setS] = useState(null);
  const [msg, setMsg] = useState({ type: "", text: "" });
  const [saving, setSaving] = useState(false);

  useEffect(() => { api.get("/api/admin/settings").then(setS).catch((e) => setMsg({ type: "err", text: e.message })); }, []);
  if (!s) return <section className="card"><p className={msg.type === "err" ? "err" : "muted"}>{msg.text || "טוען..."}</p></section>;
  // מעדכנת שדה אחד בהגדרות (בזיכרון, עד לשמירה).
  const set = (patch) => setS((x) => ({ ...x, ...patch }));

  // שולחת את ההגדרות לשרת ומציגה הודעת הצלחה או שגיאה.
  const save = async () => {
    setSaving(true); setMsg({ type: "", text: "" });
    try { setS(await api.put("/api/admin/settings", s)); setMsg({ type: "ok", text: "ההגדרות נשמרו" }); }
    catch (e) { setMsg({ type: "err", text: e.message }); } finally { setSaving(false); }
  };

  return (
    <section className="card">
      <div className="card-head"><div><h2>הגדרות</h2><p className="hint">ההגדרות חלות על מסך התצוגה.</p></div></div>
      <div className="form narrow">
        <Field label="שם בית הכנסת"><input value={s.synagogue_name} onChange={(e) => set({ synagogue_name: e.target.value })} /></Field>
        <CityPicker label="אופק (עיר לזמני היום)" value={s.city_geonameid} onChange={(id) => set({ city_geonameid: id })} />

        <h3>הודעות</h3>
        <div className="row">
          <Field label="צורת הצגה">
            <select value={s.announcement_mode} onChange={(e) => set({ announcement_mode: e.target.value })}>
              <option value="rotate">מתחלפות (אחת בכל פעם)</option>
              <option value="all">כולן יחד ברשימה</option>
            </select>
          </Field>
          <Field label="שניות בין הודעות"><input type="number" min="4" max="120" value={s.announcement_seconds} onChange={(e) => set({ announcement_seconds: Number(e.target.value) })} /></Field>
        </div>

        <h3>זמני תפילות</h3>
        <Field label="הצגת זמני מחר">
          <select value={s.show_tomorrow} onChange={(e) => set({ show_tomorrow: e.target.value })}>
            <option value="never">לא להציג</option>
            <option value="after_mincha">אחרי זמן המנחה של היום</option>
            <option value="always">תמיד</option>
          </select>
        </Field>

        <h3>שבת</h3>
        <div className="row">
          <Field label="הדלקת נרות: דקות לפני שקיעה" hint="נקבע לפי מנהג המקום, יש לאשר עם הרב.">
            <input type="number" min="0" max="90" value={s.candle_minutes} onChange={(e) => set({ candle_minutes: Number(e.target.value) })} />
          </Field>
        </div>
        <div className="row">
          <Field label="צאת השבת לפי" className="wide">
            <select value={s.havdalah_anchor} onChange={(e) => set({ havdalah_anchor: e.target.value })}>
              {meta.anchors.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
            </select>
          </Field>
          <Field label="דקות נוספות"><input type="number" min="-30" max="90" value={s.havdalah_offset} onChange={(e) => set({ havdalah_offset: Number(e.target.value) })} /></Field>
        </div>
        <p className="hint">שעת הדלקת הנרות מוצגת מעוגלת למטה, וצאת השבת מעוגלת למעלה.</p>

        <div className="actions">
          <button className="btn primary" disabled={saving} onClick={save}>{saving ? "שומר..." : "שמירת הגדרות"}</button>
          {msg.text && <span className={msg.type === "err" ? "err" : "ok"}>{msg.text}</span>}
        </div>
      </div>
    </section>
  );
}
