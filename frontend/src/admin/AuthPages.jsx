import { useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { api } from "../shared/api";
import { Field } from "./ui";
import { Eye, EyeOff } from "lucide-react";

// מסגרת משותפת למסכי כניסה/שחזור/איפוס: כרטיס במרכז עם לוגו וכותרת.
function Shell({ title, children }) {
  return (
    <div className="auth-wrap">
      <div className="auth-card">
        <img src="/logo.png" alt="" className="auth-logo" />
        <h1>{title}</h1>
        {children}
      </div>
    </div>
  );
}

// מסך כניסה: שם משתמש וסיסמה. בהצלחה מעביר ל-onLogin את פרטי המשתמש ופותח את הניהול.
export function LoginPage({ onLogin }) {
  const [f, setF] = useState({ username: "", password: "" });
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [showPssword, setShowPassword] = useState(false);
  const nav = useNavigate();
  // שליחת טופס הכניסה.
  const submit = async (e) => {
    e.preventDefault(); setErr(""); setBusy(true);
    try { onLogin(await api.post("/api/auth/login", f)); nav("/admin"); }
    catch (x) { setErr(x.message); } finally { setBusy(false); }
  };
  return (
    <Shell title="כניסת גבאים">
      <form onSubmit={submit} className="form">
        <Field label="שם משתמש"><input autoFocus autoComplete="username" value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} /></Field>
        <Field className="password" label="סיסמה"><input type={showPssword ? 'text' : 'password'} autoComplete="current-password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /><button type="button" className="toggle-password" onClick={()=> setShowPassword(!showPssword)} aria-label={showPssword ? 'הסתר סיסמה' : 'הצג סיסמה'}>{showPssword ? <Eye size={15} /> : <EyeOff size={15} />}</button></Field>
        {err && <p className="err">{err}</p>}
        <button className="btn primary block" disabled={busy}>{busy ? "נכנס..." : "כניסה"}</button>
        <Link className="small" to="/admin/forgot">שכחתי סיסמה</Link>
      </form>
    </Shell>
  );
}

// מסך שחזור סיסמה: מזינים מייל, והשרת שולח קישור איפוס (תמיד מציג אותה הודעה, כדי לא לחשוף אילו מיילים קיימים).
export function ForgotPage() {
  const [email, setEmail] = useState("");
  const [done, setDone] = useState(false);
  const [err, setErr] = useState("");
  // שליחת בקשת השחזור.
  const submit = async (e) => {
    e.preventDefault(); setErr("");
    try { await api.post("/api/auth/forgot", { email }); setDone(true); } catch (x) { setErr(x.message); }
  };
  return (
    <Shell title="שחזור סיסמה">
      {done ? (
        <p className="ok-note">אם הכתובת קיימת במערכת, נשלח אליה קישור לאיפוס הסיסמה (תקף לשעה).</p>
      ) : (
        <form onSubmit={submit} className="form">
          <Field label="כתובת המייל של המשתמש"><input type="email" dir="ltr" autoFocus value={email} onChange={(e) => setEmail(e.target.value)} /></Field>
          {err && <p className="err">{err}</p>}
          <button className="btn primary block">שליחת קישור</button>
        </form>
      )}
      <Link className="small" to="/admin/login">חזרה להתחברות</Link>
    </Shell>
  );
}

// מסך איפוס סיסמה: נפתח מהקישור שבמייל (האסימון בכתובת). מזינים סיסמה חדשה פעמיים.
export function ResetPage() {
  const [params] = useSearchParams();
  const [pw, setPw] = useState("");
  const [pw2, setPw2] = useState("");
  const [err, setErr] = useState("");
  const [done, setDone] = useState(false);
  // שליחת הסיסמה החדשה; בודקת שהשתי הסיסמאות זהות.
  const submit = async (e) => {
    e.preventDefault(); setErr("");
    if (pw !== pw2) return setErr("הסיסמאות אינן זהות");
    try { await api.post("/api/auth/reset", { token: params.get("token") || "", new_password: pw }); setDone(true); }
    catch (x) { setErr(x.message); }
  };
  return (
    <Shell title="סיסמה חדשה">
      {done ? <p className="ok-note">הסיסמה עודכנה. אפשר להתחבר.</p> : (
        <form onSubmit={submit} className="form">
          <Field label="סיסמה חדשה (8 תווים לפחות)"><input type="password" autoFocus value={pw} onChange={(e) => setPw(e.target.value)} /></Field>
          <Field label="סיסמה שוב"><input type="password" value={pw2} onChange={(e) => setPw2(e.target.value)} /></Field>
          {err && <p className="err">{err}</p>}
          <button className="btn primary block">שמירה</button>
        </form>
      )}
      <Link className="small" to="/admin/login">למסך ההתחברות</Link>
    </Shell>
  );
}
