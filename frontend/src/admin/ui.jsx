import { createContext, useContext, useEffect } from "react";

// הקשר (Context) עם נתוני העזר מהשרת (זמני יום, חודשים, סוגי תפילה). נטען ב-AdminApp ונגיש לכל הטפסים.
export const MetaContext = createContext(null);
// הוק לגישה לנתוני העזר: const meta = useMeta().
export const useMeta = () => useContext(MetaContext);

// ממירה מספר 1-30 לאותיות עבריות עם גרש/גרשיים (15 -> ט״ו). משמשת לבחירת יום בחודש עברי.
export function hebNum(n) {
  const ones = ["", "א", "ב", "ג", "ד", "ה", "ו", "ז", "ח", "ט"];
  const tens = ["", "י", "כ", "ל"];
  let s = n === 15 ? "טו" : n === 16 ? "טז" : tens[Math.floor(n / 10)] + ones[n % 10];
  return s.length === 1 ? s + "׳" : s.slice(0, -1) + "״" + s.slice(-1);
}

// שדה בטופס: כותרת, תוכן (הקלט עצמו) והערה קטנה אופציונלית.
export function Field({ label, hint, children, className = "" }) {
  return (
    <label className={`fld ${className}`}>
      <span className="fld-label">{label}</span>
      {children}
      {hint && <span className="fld-hint">{hint}</span>}
    </label>
  );
}

// מתג הפעלה/כיבוי (במקום תיבת סימון רגילה).
export function Toggle({ checked, onChange, label }) {
  return (
    <label className="tgl">
      <input type="checkbox" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      <span className="tgl-track"><i /></span>
      <span>{label}</span>
    </label>
  );
}

// חלון קופץ עם כותרת, גוף ותחתית (כפתורים). נסגר בלחיצה על הרקע או ב-Escape.
export function Modal({ title, onClose, children, footer }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);
  return (
    <div className="modal-back" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true">
        <div className="modal-head"><h2>{title}</h2><button className="x" onClick={onClose} aria-label="סגירה">×</button></div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </div>
    </div>
  );
}

// קיצורי ימות השבוע, לפי הסדר של השרת (0 = ראשון ... 6 = שבת).
const DAYS = ["א׳", "ב׳", "ג׳", "ד׳", "ה׳", "ו׳", "ש׳"];
const ALL = [0, 1, 2, 3, 4, 5, 6];

// בוחר ימי שבוע בלחיצות על כפתורים, עם קיצורים (כל הימים / א׳-ה׳ / שישי / שבת). אי אפשר לבטל את כל הימים.
export function DayChips({ value, onChange }) {
  const set = new Set(value && value.length ? value : ALL);
  // מוסיפה או מסירה יום מהבחירה.
  const toggle = (d) => {
    const next = new Set(set);
    next.has(d) ? next.delete(d) : next.add(d);
    if (next.size) onChange([...next].sort());
  };
  const preset = (arr) => onChange(arr);
  return (
    <div className="days">
      <div className="chips">
        {DAYS.map((l, d) => (
          <button type="button" key={d} className={set.has(d) ? "chip on" : "chip"} onClick={() => toggle(d)}>{l}</button>
        ))}
      </div>
      <div className="presets">
        <button type="button" onClick={() => preset(ALL)}>כל הימים</button>
        <button type="button" onClick={() => preset([0, 1, 2, 3, 4])}>א׳–ה׳</button>
        <button type="button" onClick={() => preset([5])}>שישי</button>
        <button type="button" onClick={() => preset([6])}>שבת</button>
      </div>
    </div>
  );
}

// בלוק הסינון המשותף למניינים ולתוספות: ימי שבוע, תקופה בשנה (תאריכים עבריים) וראש חודש.
// להוספת סוג סינון חדש: להוסיף כאן שדה (ובשרת: models, admin_api, rules.matches).
export function RuleFilter({ item, set }) {
  const meta = useMeta();
  const hasRange = item.month_from != null;
  // זוג בוחרים (יום + חודש עברי) לתחילת או סוף תקופה.
  const MonthDay = ({ mk, dk }) => (
    <span className="md">
      <select value={item[dk] ?? 1} onChange={(e) => set({ [dk]: Number(e.target.value) })}>
        {Array.from({ length: 30 }, (_, i) => i + 1).map((d) => <option key={d} value={d}>{hebNum(d)}</option>)}
      </select>
      <select value={item[mk] ?? 7} onChange={(e) => set({ [mk]: Number(e.target.value) })}>
        {meta.months.map((m) => <option key={m.id} value={m.id}>{m.label}</option>)}
      </select>
    </span>
  );
  return (
    <div className="rule">
      <Field label="ימים בשבוע"><DayChips value={item.weekdays} onChange={(v) => set({ weekdays: v })} /></Field>
      <Field label="תקופה בשנה">
        <Toggle
          checked={hasRange}
          label="הגבלה לתקופה (לפי תאריך עברי)"
          onChange={(on) => set(on ? { month_from: 7, day_from: 1, month_to: 6, day_to: 29 } : { month_from: null, day_from: null, month_to: null, day_to: null })}
        />
        {hasRange && (
          <div className="range"><span>מ־</span><MonthDay mk="month_from" dk="day_from" /><span>עד</span><MonthDay mk="month_to" dk="day_to" /></div>
        )}
      </Field>
      <Field label="ראש חודש">
        <select value={item.rosh_chodesh} onChange={(e) => set({ rosh_chodesh: e.target.value })}>
          <option value="any">בכל הימים</option>
          <option value="only">רק בראש חודש</option>
          <option value="exclude">לא בראש חודש</option>
        </select>
      </Field>
    </div>
  );
}

// תקציר טקסטואלי של כלל הסינון לתצוגה בטבלה, למשל "א׳–ה׳ · ט״ו חשון – ט״ו ניסן".
export function ruleSummary(item, meta) {
  const parts = [];
  const wd = item.weekdays;
  if (!wd || wd.length === 7) parts.push("כל הימים");
  else if (wd.join() === "0,1,2,3,4") parts.push("א׳–ה׳");
  else parts.push(wd.map((d) => DAYS[d]).join(" "));
  if (item.month_from != null) {
    const m = (id) => (meta.months.find((x) => x.id === id) || {}).label || "";
    parts.push(`${hebNum(item.day_from)} ${m(item.month_from)} – ${hebNum(item.day_to)} ${m(item.month_to)}`);
  }
  if (item.rosh_chodesh === "only") parts.push("ראש חודש בלבד");
  if (item.rosh_chodesh === "exclude") parts.push("לא בראש חודש");
  return parts.join(" · ");
}

// מעצבת תאריך ושעה לתצוגה בעברית בטבלאות.
export const fmtDT = (iso) =>
  iso ? new Date(iso).toLocaleDateString("he-IL", { dateStyle: "short" }) : "";
// ממירה תאריך מהשרת לפורמט של שדה datetime-local (YYYY-MM-DDTHH:mm).
export const toInputDT = (iso) => (iso ? iso.slice(0, 16) : "");

export const fmtHebrewDate = (iso) => {
  if (!iso) return "";
  return new Date(iso).toLocaleDateString("he-IL-u-ca-hebrew", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  });
};