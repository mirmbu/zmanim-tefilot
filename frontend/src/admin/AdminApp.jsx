import { useEffect, useState } from "react";
import { Navigate, NavLink, Route, Routes, useLocation, Link } from "react-router-dom";
import { api } from "../shared/api";
import "./admin.css";
import { ForgotPage, LoginPage, ResetPage } from "./AuthPages";
import PrayerTimesTab from "./PrayerTimesTab";
import AnnouncementsTab from "./AnnouncementsTab";
import SimchasTab from "./SimchasTab";
import TosafotTab from "./TosafotTab";
import SettingsTab from "./SettingsTab";
import UsersTab from "./UsersTab";
import ChangePasswordTab from "./ChangePasswordTab";
import { MetaContext } from "./ui";

// כתובות פתוחות בלי התחברות: כניסה, שכחתי סיסמה ואיפוס.
const PUBLIC = ["/admin/login", "/admin/forgot", "/admin/reset"];

// מסגרת הממשק אחרי התחברות: שורה עליונה, לשוניות וגוף הדף. טוענת את נתוני העזר לטפסים (meta) פעם אחת.
// לשונית שמיועדת למנהל ראשי מוצגת רק לו.
function Layout({ user, onLogout }) {
  const [meta, setMeta] = useState(null);
  useEffect(() => { api.get("/api/admin/meta").then(setMeta).catch(() => {}); }, []);
  // הלשוניות. להוספת לשונית: להוסיף כאן שורה [כתובת, כותרת] ו-<Route> למטה. (הלשוניות של מנהל ראשי מתווספות בתנאי user.is_main)
  const tabs = [
    ["times", "זמני תפילות"], ["announcements", "הודעות"], ["simchas", "שמחות"],["tosafot", "תוספות בתפילה"],["settings", "הגדרות"],["changePassword", "החלפת סיסמא"],
    ...(user.is_main ? [["users", "משתמשים"]] : []),
  ];
  if (!meta) return <div className="admin"><p className="muted pad">טוען...</p></div>;
  return (
    <MetaContext.Provider value={meta}>
      <div className="admin">
        <header className="top">
          <div className="top-brand"><img src="/logo.png" alt="" /><span>ממשק ניהול</span></div>
          <div className="top-user">
            <span>שלום, {user.username}</span>
            <Link to="/display" target="_blank" rel="noreferrer">מסך התצוגה ↗</Link>
            <button className="linkbtn" onClick={onLogout}>יציאה</button>
          </div>
        </header>
        <nav className="tabs">
          {tabs.map(([to, label]) => <NavLink key={to} to={`/admin/${to}`}>{label}</NavLink>)}
        </nav>
        <main className="content">
          <Routes>
            <Route index element={<Navigate to="/admin/times" replace />} />
            <Route path="times" element={<PrayerTimesTab />} />
            <Route path="announcements" element={<AnnouncementsTab />} />
            <Route path="simchas" element={<SimchasTab />} />
            <Route path="tosafot" element={<TosafotTab />} />
            <Route path="settings" element={<SettingsTab />} />
            <Route path="changePassword" element={<ChangePasswordTab me={user} />} />
            {user.is_main && <Route path="users" element={<UsersTab />} />}
            <Route path="*" element={<Navigate to="/admin/times" replace />} />
          </Routes>
        </main>
      </div>
    </MetaContext.Provider>
  );
}

// רכיב הניהול הראשי: בודק אם המשתמש מחובר (/api/auth/me) ומחליט מה להציג:
// מסכי כניסה/שחזור, או את הממשק עצמו. אם לא מחובר מנתב להתחברות.
export default function AdminApp() {
  const [user, setUser] = useState(undefined); // undefined = בודק, null = לא מחובר
  const { pathname } = useLocation();

  useEffect(() => { api.get("/api/auth/me").then(setUser).catch(() => setUser(null)); }, []);
  // יציאה: מבקשת מהשרת למחוק את ההתחברות ומנקה את המשתמש בפרונט.
  const logout = async () => { try { await api.post("/api/auth/logout"); } catch (_) {} setUser(null); };

  if (pathname.startsWith("/admin/forgot")) return <ForgotPage />;
  if (pathname.startsWith("/admin/reset")) return <ResetPage />;
  if (user === undefined) return <div className="admin"><p className="muted pad">טוען...</p></div>;
  if (user === null) {
    return pathname.startsWith("/admin/login") ? <LoginPage onLogin={setUser} /> : <Navigate to="/admin/login" replace />;
  }
  if (PUBLIC.some((p) => pathname.startsWith(p))) return <Navigate to="/admin" replace />;
  return <Layout user={user} onLogout={logout} />;
}
