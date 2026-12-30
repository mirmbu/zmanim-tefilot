import CrudTab from "./CrudTab";
import { Field, RuleFilter, Toggle, ruleSummary, useMeta } from "./ui";

// מניין חדש ריק, עם ברירות מחדל. הוא מתאים לשדות של PrayerTimeIn בשרת (admin_api.py).
const blank = () => ({
  kind: "shacharit", name: "שחרית", label: "", mode: "fixed", fixed_time: "06:00",
  anchor: "netz", offset_minutes: 0, weekdays: null, month_from: null, day_from: null,
  month_to: null, day_to: null, rosh_chodesh: "any", sort_order: 0, active: true,
});

// ממירה מניין מהשרת לצורת הטופס: מפרקת את offset_minutes לכיוון (לפני/אחרי) ומספר דקות, ומשלימה ערכי ברירת מחדל.
const fromServer = (it) => ({
  ...it,
  fixed_time: it.fixed_time || "06:00",
  anchor: it.anchor || "netz",
  _dir: it.offset_minutes > 0 ? "after" : "before",
  _abs: Math.abs(it.offset_minutes || 0),
});

// ממירה את הטופס חזרה לפורמט השרת: מאחדת כיוון+דקות לדקות עם סימן, ומאפסת את השדה שלא רלוונטי (שעה קבועה או זמן יום).
const toPayload = (it) => {
  const { _dir, _abs, id, ...rest } = it;
  const rel = it.mode === "relative";
  return {
    ...rest,
    fixed_time: rel ? null : it.fixed_time,
    anchor: rel ? it.anchor : null,
    offset_minutes: rel ? (_dir === "before" ? -1 : 1) * Number(_abs || 0) : 0,
  };
};

// טופס מניין: סוג תפילה, שם, תווית, קביעת השעה (קבועה / לפי זמן היום) והסינון (ימים, תקופה, ראש חודש).
function Form({ item, set }) {
  const meta = useMeta();
  // החלפת סוג תפילה. אם השם לא שונה ידנית, הוא מתעדכן לשם הסוג החדש.
  const changeKind = (kind) => {
    const old = meta.prayer_kinds.find((k) => k.id === item.kind);
    const now = meta.prayer_kinds.find((k) => k.id === kind);
    set({ kind, ...(item.name === old?.label || !item.name ? { name: now.label } : {}) });
  };
  return (
    <div className="form">
      <div className="row">
        <Field label="סוג תפילה">
          <select value={item.kind} onChange={(e) => changeKind(e.target.value)}>
            {meta.prayer_kinds.map((k) => <option key={k.id} value={k.id}>{k.label}</option>)}
          </select>
        </Field>
        <Field label="שם להצגה"><input value={item.name} onChange={(e) => set({ name: e.target.value })} /></Field>
        <Field label="תווית (אופציונלי)" hint='למשל "מניין ראשון"'>
          <input value={item.label} onChange={(e) => set({ label: e.target.value })} />
        </Field>
      </div>

      <Field label="קביעת השעה">
        <div className="seg">
          <button type="button" className={item.mode === "fixed" ? "on" : ""} onClick={() => set({ mode: "fixed" })}>שעה קבועה</button>
          <button type="button" className={item.mode === "relative" ? "on" : ""} onClick={() => set({ mode: "relative" })}>לפי זמן היום</button>
        </div>
      </Field>
      {item.mode === "fixed" ? (
        <Field label="שעה"><input type="time" value={item.fixed_time} onChange={(e) => set({ fixed_time: e.target.value })} /></Field>
      ) : (
        <div className="row">
          <Field label="דקות"><input type="number" min="0" max="300" value={item._abs} onChange={(e) => set({ _abs: e.target.value })} /></Field>
          <Field label="לפני / אחרי">
            <select value={item._dir} onChange={(e) => set({ _dir: e.target.value })}>
              <option value="before">לפני</option><option value="after">אחרי</option>
            </select>
          </Field>
          <Field label="זמן היום" className="wide">
            <select value={item.anchor} onChange={(e) => set({ anchor: e.target.value })}>
              {meta.anchors.map((a) => <option key={a.id} value={a.id}>{a.label}</option>)}
            </select>
          </Field>
        </div>
      )}
      {item.mode === "relative" && <p className="hint">הזמן מחושב כל יום מחדש ומעוגל כלפי מטה ל-5 דקות.</p>}

      <RuleFilter item={item} set={set} />
      <Toggle checked={item.active} onChange={(v) => set({ active: v })} label="פעיל" />
    </div>
  );
}

// לשונית זמני התפילות. להוספת עמודה בטבלה: להוסיף פריט ל-columns.
export default function PrayerTimesTab() {
  const meta = useMeta();
  // שם הזמן בעברית לפי המזהה (לעמודת השעה בטבלה).
  const anchorLabel = (id) => meta.anchors.find((a) => a.id === id)?.label || "";
  // הטקסט בעמודת השעה: שעה קבועה, או "20 דק׳ לפני שקיעה".
  const timeText = (it) => {
    if (it.mode === "fixed") return <b className="ltr">{it.fixed_time}</b>;
    const n = Math.abs(it.offset_minutes);
    return n === 0 ? `בזמן ${anchorLabel(it.anchor)}` : `${n} דק׳ ${it.offset_minutes < 0 ? "לפני" : "אחרי"} ${anchorLabel(it.anchor)}`;
  };
  return (
    <CrudTab
      title="זמני תפילות" itemName="מניין" plural="מניינים" addLabel="הוספת מניין"
      hint="כל שורה היא מניין אחד. אפשר להגדיר שעה קבועה או שעה שמחושבת מזמני היום, ולהגביל לימים או לתקופה."
      endpoint="/api/admin/prayer-times" blank={blank} fromServer={fromServer} toPayload={toPayload} Form={Form}
      columns={[
        { head: "תפילה", cell: (it) => <><b>{it.name}</b>{it.label && <div className="sub">{it.label}</div>}</> },
        { head: "שעה", cell: timeText },
        { head: "מתי", cell: (it) => <span className="sub">{ruleSummary(it, meta)}</span> },
      ]}
    />
  );
}
