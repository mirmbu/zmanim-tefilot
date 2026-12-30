import { useEffect, useState } from "react";
import { api } from "../shared/api";
import { Field, Modal, useMeta } from "./ui";
import { Eye, EyeOff } from 'lucide-react';

// לשונית המשתמשים (מנהל ראשי): רשימה, יצירה (עד המגבלה), סיסמה חדשה, השבתה ומחיקה, והחלפת הסיסמה האישית.
export default function ChangePasswordTab({ me }) {
  const [mine, setMine] = useState({ old_password: "", new_password: "" });
  const [mineMsg, setMineMsg] = useState({ type: "", text: "" });


  // החלפת הסיסמה של המשתמש המחובר (דורשת את הסיסמה הנוכחית).
  const changeMine = async () => {
    setMineMsg({ type: "", text: "" });
    try {
      await api.post("/api/auth/change-password", mine);
      setMine({ old_password: "", new_password: "" });
      setMineMsg({ type: "ok", text: "הסיסמה הוחלפה" });
    } catch (e) { setMineMsg({ type: "err", text: e.message }); }
  };

  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);

  return (
    <>
      <section className="card">
        <div className="card-head"><div><h2>החלפת הסיסמה שלי</h2><p className="hint">מחובר/ת כ-{me.username}</p></div></div>
        <div className="form narrow">
          <div className="row">
            <Field className="current-password" label="סיסמה נוכחית"><input type={showCurrentPassword ? 'text' : 'password'} value={mine.old_password} onChange={(e) => setMine({ ...mine, old_password: e.target.value })} /><button type="button" className="toggle-password" onClick={()=> setShowCurrentPassword(!showCurrentPassword)} aria-label={showCurrentPassword ? 'הסתר סיסמה' : 'הצג סיסמה'}>{showCurrentPassword ? <Eye size={17} /> : <EyeOff size={17} />}</button></Field>
            <Field className="new-password" label="סיסמה חדשה (8 תווים לפחות)"><input type={showNewPassword ? 'text' : 'password'} value={mine.new_password} onChange={(e) => setMine({ ...mine, new_password: e.target.value })} /><button type="button" className="toggle-password" onClick={()=> setShowNewPassword(!showNewPassword)} aria-label={showNewPassword ? 'הסתר סיסמה' : 'הצג סיסמה'}>{showNewPassword ? <Eye size={17} /> : <EyeOff size={17} />}</button></Field>
          </div>
          <div className="actions"><button className="btn primary" onClick={changeMine}>החלפה</button>{mineMsg.text && <span className={mineMsg.type === "err" ? "err" : "ok"}>{mineMsg.text}</span>}</div>
        </div>
      </section>
    </>
  );
}
