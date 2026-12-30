// לקוח ה-API: כל הקריאות לשרת עוברות דרך הקובץ הזה, כדי שטיפול בשגיאות והתחברות יהיה במקום אחד.
// שימוש: await api.get('/api/...'), api.post(path, body), api.put, api.del, api.upload(file).
// זיהוי אותיות עבריות, כדי להציג למשתמש רק הודעות שגיאה בעברית.
const HEBREW = /[\u0590-\u05FF]/;

// מחלצת הודעת שגיאה קריאה מתשובת השרת.
// הודעה טקסטואלית מוצגת כמו שהיא. בשגיאות אימות (422) מוצגות רק ההודעות בעברית, אחרת הודעה כללית.
function messageFrom(body, status) {
  const d = body && body.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) {
    const msgs = d.map((e) => String(e.msg || "").replace(/^Value error, /, "")).filter((m) => HEBREW.test(m));
    return msgs.length ? msgs.join(" · ") : "יש לבדוק את הנתונים שהוזנו";
  }
  return `שגיאה ${status}`;
}

// הפונקציה הבסיסית לכל קריאה: שולחת בקשה, ממירה גוף ל-JSON, וזורקת Error עם הודעה בעברית (ועם err.status) אם נכשלה.
// מחזירה JSON, או Blob (קובץ להורדה) אם התשובה אינה JSON, או null בקוד 204.
async function request(path, options = {}) {
  const isForm = options.body instanceof FormData;
  const res = await fetch(path, {
    ...options,
    headers: isForm ? undefined : { "Content-Type": "application/json", ...(options.headers || {}) },
    body: isForm || options.body === undefined ? options.body : JSON.stringify(options.body),
  });
  if (!res.ok) {
    let body = null;
    try { body = await res.json(); } catch (_) {}
    const err = new Error(messageFrom(body, res.status));
    err.status = res.status;
    throw err;
  }
  if (res.status === 204) return null;
  const type = res.headers.get("content-type") || "";
  return type.includes("application/json") ? res.json() : res.blob();
}

// הפונקציות שהרכיבים משתמשים בהן. הכתובות מתחילות ב-/api (בפיתוח עוברות ל-localhost:8000 דרך vite.config.js).
export const api = {
  get: (p) => request(p),
  post: (p, body) => request(p, { method: "POST", body }),
  put: (p, body) => request(p, { method: "PUT", body }),
  del: (p) => request(p, { method: "DELETE" }),
  // מעלה קובץ (תמונה להודעה) כ-FormData. מחזיר {filename, url}.
  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return request("/api/admin/upload", { method: "POST", body: fd });
  },
};
