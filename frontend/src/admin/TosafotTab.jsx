import CrudTab from "./CrudTab";
import { Field, RuleFilter, Toggle, ruleSummary, useMeta } from "./ui";

// תוספת חדשה ריקה. תואמת ל-TosafaIn בשרת.
const blank = () => ({
  text: "", prayers: [], weekdays: null, month_from: null, day_from: null, month_to: null,
  day_to: null, rosh_chodesh: "any", sort_order: 0, active: true,
});
// מסירה את ה-id לפני שליחה לשרת.
const toPayload = ({ id, ...rest }) => rest;

// טופס תוספת: טקסט, תפילות (ריק = כללי), סינון וסדר.
function Form({ item, set }) {
  const meta = useMeta();
  // מוסיפה או מסירה תפילה מהרשימה.
  const toggle = (p) => set({ prayers: item.prayers.includes(p) ? item.prayers.filter((x) => x !== p) : [...item.prayers, p] });
  return (
    <div className="form">
      <Field label="הטקסט שיוצג" hint='למשל: "יעלה ויבוא" או "אין תחנון". הכללים וההגדרות נקבעים על ידי הרב והגבאים.'>
        <textarea rows={2} value={item.text} onChange={(e) => set({ text: e.target.value })} />
      </Field>
      <Field label="באילו תפילות (ריק = כללי)">
        <div className="chips wrap">
          {meta.tosafa_prayers.map((p) => (
            <button type="button" key={p.id} className={item.prayers.includes(p.id) ? "chip on wide" : "chip wide"} onClick={() => toggle(p.id)}>{p.label}</button>
          ))}
        </div>
      </Field>
      <RuleFilter item={item} set={set} />
      <div className="row">
        <Field label="סדר תצוגה" hint="מספר נמוך מוצג קודם (0 = ראשון)"><input type="number" value={item.sort_order} onChange={(e) => set({ sort_order: Number(e.target.value) })} /></Field>
        <Toggle checked={item.active} onChange={(v) => set({ active: v })} label="פעיל" />
      </div>
    </div>
  );
}

// לשונית התוספות בתפילה (מנהל ראשי בלבד). הטבלה מתחילה ריקה: את התוספות והתאריכים קובעים הרב והגבאים.
export default function TosafotTab() {
  const meta = useMeta();
  // שם התפילה בעברית לפי המזהה.
  const label = (id) => meta.tosafa_prayers.find((p) => p.id === id)?.label;
  return (
    <CrudTab
      title="תוספות בתפילה" itemName="תוספת" plural="תוספות" addLabel="הוספת תוספת"
      hint="מוצגות בצד שמאל של המסך. היום העברי מתחלף בשקיעה. הטבלה מתחילה ריקה: את התוספות והתאריכים קובעים הרב והגבאים."
      endpoint="/api/admin/tosafot" blank={blank} toPayload={toPayload} Form={Form}
      columns={[
        { head: "תוספת", cell: (it) => <b>{it.text}</b> },
        { head: "תפילות", cell: (it) => <span className="sub">{it.prayers.length ? it.prayers.map(label).join(", ") : "כללי"}</span> },
        { head: "מתי", cell: (it) => <span className="sub">{ruleSummary(it, meta)}</span> },
      ]}
    />
  );
}
