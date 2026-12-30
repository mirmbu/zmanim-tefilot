import CrudTab from "./CrudTab";
import { Field, Toggle, fmtDT, toInputDT, fmtHebrewDate } from "./ui";

// סוגי השמחות לבחירה. לשינוי הרשימה - לערוך כאן ("אחר" מאפשר טקסט חופשי).
const KINDS = ["בר מצווה", "חתונה", "ברית", "אירוסין", "שבת חתן", "פדיון הבן", "הולדת בן", "הולדת בת"];
// ניסוחי "כמה ימים מראש להציג". האינדקס הוא מספר הימים (0-5) ונשלח לשרת כ-show_days_before.
const BEFORE = ["ביום האירוע בלבד", "יום לפני", "יומיים לפני", "3 ימים לפני", "4 ימים לפני", "5 ימים לפני"];

// שמחה חדשה ריקה. תואמת ל-SimchaIn בשרת.
const blank = () => ({ kind: "בר מצווה", title: "", event_at: "", place: "", note: "", show_days_before: 1, active: true });
// ממירה את מועד האירוע לפורמט של datetime-local.
const fromServer = (it) => ({ ...it, event_at: toInputDT(it.event_at) });
// מסירה את ה-id לפני שליחה לשרת.
const toPayload = ({ id, ...rest }) => rest;

// טופס שמחה: סוג, שמות, מועד, מקום, הערה וכמה ימים מראש להציג.
function Form({ item, set }) {
  const preset = KINDS.includes(item.kind);
  return (
    <div className="form">
      <div className="row">
        <Field label="סוג השמחה">
          <select value={preset ? item.kind : "אחר"} onChange={(e) => set({ kind: e.target.value === "אחר" ? "" : e.target.value })}>
            {KINDS.map((k) => <option key={k}>{k}</option>)}<option>אחר</option>
          </select>
        </Field>
        {!preset && <Field label="סוג (חופשי)"><input value={item.kind} onChange={(e) => set({ kind: e.target.value })} /></Field>}
      </div>
      <Field label="שמות / תיאור"><input value={item.title} onChange={(e) => set({ title: e.target.value })} placeholder="למשל: בר המצווה של דוד בן יעקב" /></Field>
      <div className="row">
        <Field label="תאריך"><input type="date" value={item.event_at} onChange={(e) => set({ event_at: e.target.value })} /></Field>
        <Field label="שעה (אופציונלי)"><input type="time" value={item.event_time || ""} onChange={(e) => set({ event_time: e.target.value })} /></Field>
        <Field label="(אופציונלי) מקום"><input value={item.place} onChange={(e) => set({ place: e.target.value })} /></Field>
      </div>
      <Field label="הערה (אופציונלי)"><input value={item.note} onChange={(e) => set({ note: e.target.value })} /></Field>
      <div className="row">
        <Field label="להציג במסך">
          <select value={item.show_days_before} onChange={(e) => set({ show_days_before: Number(e.target.value) })}>
            {BEFORE.map((l, i) => <option key={i} value={i}>{l}</option>)}
          </select>
        </Field>
        <Toggle checked={item.active} onChange={(v) => set({ active: v })} label="פעיל" />
      </div>
    </div>
  );
}

// לשונית שמחות הקהילה.
export default function SimchasTab() {
  return (
    <CrudTab
      title="שמחות הקהילה" itemName="שמחה" plural="שמחות" addLabel="שמחה חדשה"
      hint="מוצגות בתחתית המסך, החל מהמספר הימים שנבחר ועד יום האירוע."
      endpoint="/api/admin/simchas" blank={blank} fromServer={fromServer} toPayload={toPayload} Form={Form}
      columns={[
        { head: "שמחה", cell: (it) => <><b>{it.title}</b><div className="sub">{it.kind}</div></> },
        { head: "מועד", cell: (it) => <>{fmtDT(it.event_at)}{it.event_time && ' · '+ it.event_time}{it.place && <div className="sub">{it.place}</div>}</> },
        { head: "מוצגת", cell: (it) => <span className="sub">{BEFORE[it.show_days_before]}</span> },
      ]}
    />
  );
}
