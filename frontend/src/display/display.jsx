import { useEffect, useRef, useState } from "react";
import "./display.css";

// מסך התצוגה לבית הכנסת. מצויר על "בד" קבוע של 1920x1080 שמוגדל/מוקטן לגודל המסך האמיתי (useScale),
// כך שהעיצוב נראה אותו דבר על כל טלוויזיה. המידע מגיע מ-GET /api/display ומתרענן כל דקה.
// העיצוב עצמו נמצא ב-display.css.
const W = 1920;
const H = 1080;
// משלימה מספר לשתי ספרות (5 -> "05"), לשעון.
const pad = (n) => String(n).padStart(2, "0");

// הוק: מחשב את יחס ההגדלה של הבד לפי גודל החלון, ומתעדכן בשינוי גודל.
function useScale() {
  const [scale, setScale] = useState(1);
  useEffect(() => {
    const fit = () => setScale(Math.min(window.innerWidth / W, window.innerHeight / H));
    fit();
    window.addEventListener("resize", fit);
    return () => window.removeEventListener("resize", fit);
  }, []);
  return scale;
}

// הוק: מחזיר את הזמן הנוכחי ומתעדכן כל שנייה (לשעון בכותרת).
function useClock() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);
  return now;
}

// הוק: טוען את נתוני המסך מהשרת בעת הפתיחה וכל 60 שניות.
// אם השרת לא זמין, ממשיך להציג את הנתונים האחרונים ומסמן offline.
// מרענן את הדף פעם ביממה כדי לקבל גרסאות חדשות של האתר.
function useDisplayData() {
  const [data, setData] = useState(null);
  const [offline, setOffline] = useState(false);
  useEffect(() => {
    let alive = true;
    const started = Date.now();
    // קריאה אחת לשרת: מעדכנת את הנתונים, או מסמנת offline אם נכשלה.
    const load = async () => {
      try {
        const res = await fetch("/api/display", { cache: "no-store" });
        if (!res.ok) throw new Error(res.status);
        const json = await res.json();
        if (alive) { setData(json); setOffline(false); }
        if (Date.now() - started > 24 * 3600 * 1000) window.location.reload(); // רענון יומי
      } catch (_) {
        if (alive) setOffline(true);
      }
    };
    load();
    const t = setInterval(load, 60000);
    return () => { alive = false; clearInterval(t); };
  }, []);
  return { data, offline };
}

// קופסה שגוללת את התוכן אוטומטית (למעלה ולמטה לאט) כשהוא ארוך מהמקום הפנוי; אחרת לא זזה.
// משמשת בזמני היום, תוספות והודעות, כדי שלעולם לא יחתך טקסט.
// הגלילה מחושבת מחדש בכל פריים (requestAnimationFrame): בכל פעם נמדד גובה התוכן והמסגרת בפועל.
// לכן אין "מדידה ישנה" שיכולה להישאר: אם גופן נטען באיחור, חלון משתנה בגודלו או שהתוכן מתעדכן,
// הגלילה מתאימה את עצמה מיד ותמיד מגיעה עד הסוף האמיתי של התוכן.
// SPEED = מהירות בפיקסלים לשנייה, PAUSE = כמה זמן (במילישניות) עומדים בראש ובסוף לפני שחוזרים.
function AutoScroll({ children, className = "" }) {
  const box = useRef(null);
  useEffect(() => {
    const el = box.current;
    if (!el) return undefined;
    const SPEED = 28;
    const PAUSE = 3000;
    let raf = 0;
    let last = performance.now();
    let pos = 0; // המיקום הנוכחי (מספר עשרוני, כדי שהתנועה תהיה חלקה)
    let dir = 1; // 1 = כלפי מטה, -1 = כלפי מעלה
    let pausedUntil = last + PAUSE;
    const tick = (now) => {
      const max = el.scrollHeight - el.clientHeight; // נמדד מחדש בכל פריים
      if (max <= 2) {
        // אין מה לגלול: התוכן נכנס כולו במסגרת
        if (el.scrollTop !== 0) el.scrollTop = 0;
        pos = 0;
        dir = 1;
        pausedUntil = now + PAUSE;
      } else if (now >= pausedUntil) {
        const dt = Math.min(now - last, 100) / 1000; // מגביל קפיצה גדולה (למשל אחרי שהלשונית הייתה ברקע)
        pos = Math.min(max, Math.max(0, pos + dir * SPEED * dt));
        el.scrollTop = pos;
        if (pos >= max || pos <= 0) {
          dir = -dir;
          pausedUntil = now + PAUSE;
        }
      } else {
        pos = Math.min(pos, max); // אם התוכן התקצר בזמן ההמתנה
      }
      last = now;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);
  return (
    <div ref={box} className={`autoscroll ${className}`}>
      {children}
    </div>
  );
}

// גלילה אופקית אוטומטית: כמו AutoScroll, אבל לרוחב. כשהתוכן רחב מהמסגרת הוא נע לאט הצידה ובחזרה,
// ואם הוא נכנס במסגרת הוא לא זז. המדידה נעשית מחדש בכל פריים, ולכן היא תמיד מגיעה לסוף האמיתי.
// התנועה נעשית ב-transform (translateX). בעברית התוכן מתחיל בצד ימין ונחתך בצד שמאל,
// ולכן כדי לחשוף את הסוף מזיזים אותו ימינה (ערך חיובי).
// SPEED = פיקסלים לשנייה, PAUSE = המתנה (מילישניות) בכל קצה.
function AutoScrollX({ children, className = "" }) {
  const view = useRef(null);
  const track = useRef(null);
  useEffect(() => {
    const v = view.current;
    const t = track.current;
    if (!v || !t) return undefined;
    const SPEED = 45;
    const PAUSE = 3000;
    let raf = 0;
    let last = performance.now();
    let pos = 0;
    let dir = 1;
    let pausedUntil = last + PAUSE;
    const tick = (now) => {
      const max = t.scrollWidth - v.clientWidth; // נמדד מחדש בכל פריים
      if (max <= 2) {
        pos = 0;
        dir = 1;
        pausedUntil = now + PAUSE;
      } else if (now >= pausedUntil) {
        const dt = Math.min(now - last, 100) / 1000;
        pos = Math.min(max, Math.max(0, pos + dir * SPEED * dt));
        if (pos >= max || pos <= 0) {
          dir = -dir;
          pausedUntil = now + PAUSE;
        }
      } else {
        pos = Math.min(pos, max);
      }
      t.style.transform = pos > 0 ? `translateX(${pos}px)` : "";
      last = now;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);
  return (
    <div ref={view} className={`autoscrollx ${className}`}>
      <div ref={track} className="ax-track">
        {children}
      </div>
    </div>
  );
}

// הכותרת העליונה: תאריך עברי ואירועי היום (ימין), לוגו (מרכז), שעון ותאריך לועזי (שמאל).
function Header({ data, now }) {
  const d = data.date;
  return (
    <header className="hd">
      <div className="hd-side hd-right">
        <div className="hd-weekday">{d.hebrew_weekday}</div>
        <div className="hd-hebdate">{d.hebrew}</div>
        {d.events.length > 0 && (
          <div className="hd-events">{d.events.map((e) => <span key={e}>{e}</span>)}</div>
        )}
      </div>
      <img className="hd-logo" src="/logo.png" alt={data.synagogue_name} />
      <div className="hd-side hd-left">
        <div className="hd-clock">{pad(now.getHours())}:{pad(now.getMinutes())}</div>
        <div className="hd-greg">{d.gregorian}</div>
      </div>
    </header>
  );
}

// פאנל זמני התפילות (ימין): למעלה היום ומתחתיו התפילות של אותו יום (שורה לכל תפילה עם כל המניינים שלה),
// ומתחתיו בלוק של מחר באותה צורה (מוצג לפי ההגדרה "הצגת זמני מחר": לעולם לא / אחרי המנחה / תמיד).
// אם יש הרבה מניינים והתוכן ארוך מהמקום, הוא גולל אוטומטית (AutoScroll).
function PrayerPanel({ prayers }) {
  const blocks = [prayers.today, prayers.tomorrow].filter(Boolean);
  return (
    <section className="panel pp">
      <div className="panel-head"><span>זמני תפילות</span></div>
      <AutoScroll className="pp-body">
        {blocks.map((b, i) => (
          <div className={i === 0 ? "pp-block" : "pp-block pp-next"} key={i}>
            <div className="pp-label">{b.label}</div>
            {b.groups.length === 0 && <div className="empty">לא הוגדרו זמני תפילות ליום זה</div>}
            {b.groups.map((g) => (
              <div className="pp-group" key={g.kind + g.name}>
                <div className="pp-name">{g.name}</div>
                <div className="pp-times">
                  {g.times.map((t, j) => (
                    <span className="pp-t" key={j}>
                      {t.label && <span className="pp-tag">{t.label}</span>}
                      <span className="pp-time">{t.time}</span>
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ))}
      </AutoScroll>
    </section>
  );
}


// פאנל זמני היום (ימין): שורה לכל זמן עם כל השיטות, ובתחתיתו הדלקת נרות וצאת שבת של השבת הקרובה.
function ZmanimPanel({ zmanim, errors }) {
  const sh = zmanim.shabbat;
  return (
    <section className="panel zp">
      <div className="panel-head">
        <span>זמני היום</span>
        <small>{zmanim.for_hebrew_date}</small>
      </div>
      <AutoScroll className="zp-rows">
        {zmanim.rows.length === 0 && (
          <div className="empty pad">{errors.length ? "זמני היום אינם זמינים כרגע" : "אין נתונים"}</div>
        )}
        {zmanim.rows.map((r) => (
          <div className="z-row" key={r.title}>
            <div className="z-title">{r.title}</div>
            <div className="z-times">
              {r.items.map((it, i) => (
                <span className="z-item" key={i}>
                  {it.label && <span className="z-method">{it.label}</span>}
                  <span className="z-time">{it.time}</span>
                </span>
              ))}
            </div>
          </div>
        ))}
      </AutoScroll>
      {(sh.candles || sh.havdalah) && (
        <div className="shabbat">
          <div className="sh-title">{sh.parasha ? `שבת פרשת ${sh.parasha}` : "שבת"}</div>
          <div className="sh-times">
            {sh.candles && <span>הדלקת נרות <b>{sh.candles}</b></span>}
            {sh.havdalah && <span>צאת השבת <b>{sh.havdalah}</b></span>}
          </div>
        </div>
      )}
    </section>
  );
}

// פס התוספות בתפילה (הפס הכחול העליון, מתחת לכותרת): כל תוספת היא פריט עם הטקסט שלה,
// ומתחתיו באילו תפילות היא נאמרת. הפריטים בשורה אחת, ואם הם רחבים מהמסך הם גוללים לרוחב (AutoScrollX).
function TosafotStrip({ items }) {
  return (
    <section className="tstrip">
      <div className="ts-label">תוספות<br />בתפילה</div>
      <AutoScrollX className="ts-view">
        {items.length === 0 && <div className="empty">אין תוספות מיוחדות להיום</div>}
        {items.map((t, i) => (
          <div className="ts-item" key={i}>
            <div className="ts-text">{t.text}</div>
            {t.prayers.length > 0 && (
              <div className="ts-chips">{t.prayers.map((p) => <span key={p}>{p}</span>)}</div>
            )}
          </div>
        ))}
      </AutoScrollX>
    </section>
  );
}

// אזור ההודעות במרכז. במצב rotate מציג הודעה אחת ומחליף כל כמה שניות (ההגדרות), עם נקודות התקדמות;
// במצב all מציג את כולן ברשימה. בלי הודעות מציג את שם בית הכנסת.
function Announcements({ items, mode, seconds, name }) {
  const [idx, setIdx] = useState(0);
  useEffect(() => setIdx(0), [items.length]);
  useEffect(() => {
    if (mode !== "rotate" || items.length < 2) return undefined;
    const t = setInterval(() => setIdx((i) => (i + 1) % items.length), seconds * 1000);
    return () => clearInterval(t);
  }, [mode, items.length, seconds]);

  if (items.length === 0) {
    return (
      <section className="panel ap ap-empty">
        <div className="orn" />
        <div className="ap-welcome">{name}</div>
      </section>
    );
  }
  if (mode === "all") {
    return (
      <section className="panel ap">
        <div className="panel-head"><span>הודעות</span></div>
        <AutoScroll className="ap-all">
          {items.map((a) => (
            <article className="ap-mini" key={a.id}>
              {a.image_url && <img src={a.image_url} alt="" />}
              <div>
                {a.title && <h3>{a.title}</h3>}
                {a.body && <p>{a.body}</p>}
              </div>
            </article>
          ))}
        </AutoScroll>
      </section>
    );
  }
  const a = items[Math.min(idx, items.length - 1)];
  return (
    <section className="panel ap">
      <div className="panel-head"><span>הודעות</span></div>
      <article className="ap-one" key={a.id}>
        {a.image_url && <img className="ap-img" src={a.image_url} alt="" />}
        {a.title && <h2>{a.title}</h2>}
        {a.body && <p>{a.body}</p>}
      </article>
      {items.length > 1 && (
        <div className="dots">
          {items.map((x, i) => <i key={x.id} className={i === idx ? "on" : ""} />)}
        </div>
      )}
    </section>
  );
}

// פס השמחות בתחתית: עד 3 כרטיסים בכל פעם, ואם יש יותר מחליף עמוד כל 10 שניות.
function SimchasBar({ items }) {
  const PER = 3;
  const [page, setPage] = useState(0);
  const pages = Math.max(1, Math.ceil(items.length / PER));
  useEffect(() => setPage(0), [items.length]);
  useEffect(() => {
    if (pages < 2) return undefined;
    const t = setInterval(() => setPage((p) => (p + 1) % pages), 10000);
    return () => clearInterval(t);
  }, [pages]);
  const shown = items.slice(page * PER, page * PER + PER);
  return (
    <section className="sb">
      <div className="sb-label">שמחות<br />בקהילה</div>
      <div className="sb-cards" key={page}>
        {items.length === 0 && <div className="empty">אין שמחות קרובות</div>}
        {shown.map((s) => (
          <div className="sb-card" key={s.id}>
            <div className="sb-top">
              <span className="sb-kind">{s.kind}</span>
              <span className="sb-rel">{s.relative}</span>
            </div>
            <div className="sb-title">{s.title}</div>
            <div className="sb-when">{s.when}{s.place ? ` · ${s.place}` : ""}</div>
            {s.note && <div className="sb-note">{s.note}</div>}
          </div>
        ))}
      </div>
      {pages > 1 && <div className="sb-page">{page + 1}/{pages}</div>}
    </section>
  );
}

// הרכיב הראשי של המסך. סדר האזורים: כותרת, פס תוספות (כחול), אזור מרכזי (מימין לשמאל: זמני תפילות | הודעות | זמני יום), שמחות.
// לשינוי סדר או הוספת אזור: לערוך את ה-return ואת ה-grid ב-display.css (.stage ו-.main).
export default function Display() {
  const scale = useScale();
  const now = useClock();
  const { data, offline } = useDisplayData();

  useEffect(() => { document.title = data ? data.synagogue_name : "מסך תצוגה"; }, [data]);

  return (
    <div className="stage-wrap">
      <div className="stage" style={{ transform: `translate(-50%, -50%) scale(${scale})` }}>
        {!data ? (
          <div className="loading">{offline ? "אין חיבור לשרת..." : "טוען..."}</div>
        ) : (
          <>
            <Header data={data} now={now} />
            <TosafotStrip items={data.tosafot} />
            <div className="main">
              <PrayerPanel prayers={data.prayers} />
              <Announcements
                items={data.announcements}
                mode={data.announcement_mode}
                seconds={data.announcement_seconds}
                name={data.synagogue_name}
              />
              <ZmanimPanel zmanim={data.zmanim} errors={data.errors} />
            </div>
            <SimchasBar items={data.simchas} />
            {offline && <div className="offline">אין חיבור לשרת · מוצגים הנתונים האחרונים</div>}
          </>
        )}
      </div>
    </div>
  );
}
