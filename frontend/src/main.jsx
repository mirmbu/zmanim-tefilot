import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router-dom";
// גופנים מקומיים (נארזים בפרויקט, בלי תלות באינטרנט): Frank Ruhl Libre לכותרות ושעות, Heebo לטקסט.
// ה-latin נדרש בשביל הספרות. להחלפת גופן: להתקין חבילת @fontsource אחרת, לשנות כאן, ולעדכן --serif/--sans ב-theme.css.
import "@fontsource/frank-ruhl-libre/hebrew-500.css";
import "@fontsource/frank-ruhl-libre/hebrew-700.css";
import "@fontsource/frank-ruhl-libre/hebrew-900.css";
import "@fontsource/frank-ruhl-libre/latin-500.css";
import "@fontsource/frank-ruhl-libre/latin-700.css";
import "@fontsource/frank-ruhl-libre/latin-900.css";
import "@fontsource/heebo/hebrew-400.css";
import "@fontsource/heebo/hebrew-500.css";
import "@fontsource/heebo/hebrew-700.css";
import "@fontsource/heebo/latin-400.css";
import "@fontsource/heebo/latin-500.css";
import "@fontsource/heebo/latin-700.css";
// משתני הצבעים והגופנים הכלליים.
import "./theme.css";
import ExportPage from "./export/ExportPage.jsx";
import Display from "./display/display.jsx";
import AdminApp from "./admin/AdminApp.jsx";
import LandingPage from "./landing/landingPage.jsx";


// נקודת הכניסה של הפרונט. שלושה מסכים לפי הכתובת:
//   /         -> מסך כניסה (landing/LandingPage.jsx)
//   /export   -> ייצוא לאקסל (export/ExportPage.jsx)
//   /display  -> מסך התצוגה לבית הכנסת (display/Display.jsx)
//   /admin/*  -> ממשק ניהול לגבאים (admin/AdminApp.jsx)
// להוספת מסך חדש: ליצור רכיב ולהוסיף כאן <Route>.
createRoot(document.getElementById("root")).render(
  <BrowserRouter>
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/admin/*" element={<AdminApp />} />
      <Route path="/display" element={<Display />} />
      <Route path="/export" element={<ExportPage />} />
    </Routes>
  </BrowserRouter>
);
