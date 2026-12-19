/* status-notch: floating Status + Debug notch. Load at the end of <body>, before your app scripts.
   Public API (also on window.StatusNotch): toast, runTask, liveProgress, yieldIfDue, dlog, derr, downloadLogs, Activity, Debug.
   App name (storage keys, log file names): <meta name="status-notch-app" content="my-site">. Colours: theme.css. */
(() => {
"use strict";
if (window.StatusNotch) return;
// Built-in icons, so there is no icon-library dependency.
const _ICON_PATHS = { check: "M5 12.5l4.5 4.5L19 7.5", warning: "M12 4L2.5 20h19L12 4zM12 10v4M12 17v.5", info: "M12 11v7M12 6v.5", close: "M6 6l12 12M18 6L6 18" };
const _notchIcon = name => `<svg class="sn-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${_ICON_PATHS[name]}"/></svg>`;
const esc = v => String(v ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const NOTCH_APP = document.querySelector('meta[name="status-notch-app"]')?.content || "site";
const VIEW_KEY = `statusNotch:${NOTCH_APP}:view`;
// Two always-on status notches in one smoked-glass dock, switched with a Pasito-style stepper:
//   1. STATUS  what the portal is doing for you: running jobs with live progress, and everything that finished.
//   2. DEBUG   the technical trail: requests with timings, scan/upload phases, worker events, errors.
// Neither ever disappears. Both keep updating while the other is showing (a dot on the stepper marks unseen news),
// and both keep their history, even across a page reload (sessionStorage), so earlier activity can still be read.
// Use toast() for messages, dlog() / derr() for technical detail.

// ── Log storage ─────────────────────────────────────────────────────────────────────────────────────────
// Both logs (Status + Debug) keep up to LOG_MAX entries, NEWEST FIRST, and survive reloads in IndexedDB
// (sessionStorage is far too small for 5000 entries).
const LOG_MAX = 5000;
const LogDB = (() => {
  const open = () => new Promise((resolve, reject) => {
    const r = indexedDB.open(`statusNotch-${NOTCH_APP}`, 1);
    r.onupgradeneeded = () => r.result.createObjectStore("kv");
    r.onsuccess = () => resolve(r.result);
    r.onerror = () => reject(r.error || new Error("could not open the log database"));
  });
  return {
    async get(key) {
      const db = await open();
      try { return await new Promise((resolve, reject) => { const q = db.transaction("kv").objectStore("kv").get(key); q.onsuccess = () => resolve(q.result); q.onerror = () => reject(q.error); }); }
      finally { db.close(); }
    },
    async set(key, value) {
      const db = await open();
      try { await new Promise((resolve, reject) => { const tx = db.transaction("kv", "readwrite"); tx.objectStore("kv").put(value, key); tx.oncomplete = resolve; tx.onerror = () => reject(tx.error); tx.onabort = () => reject(tx.error || new Error("log write aborted")); }); }
      finally { db.close(); }
    }
  };
})();
// Keeps context objects JSON-safe and bounded so 5000 entries can never balloon.
function compactCtx(ctx, limit = 6000) {
  if (ctx === undefined || ctx === null) return undefined;
  try {
    const text = JSON.stringify(ctx, (k, v) => v instanceof Error ? { name: v.name, message: v.message, stack: String(v.stack || "").split("\n").slice(0, 5) } : v);
    if (text === undefined) return undefined;
    return text.length <= limit ? JSON.parse(text) : { truncated: true, originalChars: text.length, preview: text.slice(0, limit) };
  } catch (e) { return { unserialisable: String(e?.message || e) }; }
}
// Everything useful about an error, whatever produced it (API error, network error, thrown string...).
function errorCtx(error) {
  if (!error) return undefined;
  if (typeof error !== "object") return { value: String(error) };
  const ctx = { name: error.name, message: error.message };
  for (const k of ["status", "apiCode", "code", "route", "requestId", "stage", "retryPrepare"]) if (error[k] !== undefined && error[k] !== "") ctx[k] = error[k];
  if (error.payload && typeof error.payload === "object") { const { trace, errors, ...rest } = error.payload; ctx.payload = rest; if (Array.isArray(errors)) ctx.itemErrors = errors.length; }
  if (error.stack) ctx.stack = String(error.stack).split("\n").slice(0, 5).map(x => x.trim());
  return ctx;
}

const Debug = (() => {
  const entries = [];                      // newest first
  const subs = new Set();
  const t0 = performance.now();
  const session = Date.now().toString(36);
  let seq = 0, loaded = false, saveTimer = 0, persistWarned = false;
  const stamp = ms => new Date(ms).toLocaleTimeString([], { hour12: false });
  const line = (e, full = false) => {
    const c = e.ctx === undefined ? "" : (() => { try { const t = JSON.stringify(e.ctx); return ` ${full ? t.slice(0, 3000) : t.slice(0, 400)}${!full && t.length > 400 ? "…" : ""}`; } catch { return ""; } })();
    return `${stamp(e.at)}.${String(e.at % 1000).padStart(3, "0")} ${e.level.toUpperCase().padEnd(5)} #${e.n} ${e.text}${c}`;
  };
  const persist = () => {
    if (!loaded || saveTimer) return;
    saveTimer = setTimeout(async () => {
      saveTimer = 0;
      try { await LogDB.set("debug", entries); }
      catch (e) { if (!persistWarned) { persistWarned = true; add(`debug log could not be saved to IndexedDB (kept in memory only): ${e?.name || ""} ${e?.message || e}`, "warn"); } }
    }, 800);
  };
  function add(text, level = "info", ctx) {
    const e = { n: ++seq, session, at: Date.now(), level, text: String(text) };
    const c = compactCtx(ctx); if (c !== undefined) e.ctx = c;
    entries.unshift(e);
    if (entries.length > LOG_MAX) entries.length = LOG_MAX;
    persist();
    subs.forEach(fn => { try { fn(e); } catch {} });
    return e;
  }
  try {
    LogDB.get("debug").then(saved => { if (Array.isArray(saved)) { entries.push(...saved); if (entries.length > LOG_MAX) entries.length = LOG_MAX; } })
      .catch(e => { persistWarned = true; add(`earlier debug log could not be loaded: ${e?.name || ""} ${e?.message || e}`, "warn"); })
      .finally(() => { loaded = true; persist(); subs.forEach(fn => { try { fn(null); } catch {} }); });
  } catch (e) { loaded = true; }
  return {
    entries, line, stamp, max: LOG_MAX,
    log: add,
    subscribe(fn) { subs.add(fn); return () => subs.delete(fn); },
    clear() { entries.length = 0; persist(); subs.forEach(fn => { try { fn(null); } catch {} }); },
    text() { return entries.map(e => line(e, true)).join("\n"); },
    sinceStart() { return performance.now() - t0; }
  };
})();
// dlog("text") / dlog("text", "warn" | "error" | "ok" | "trace", { any: "context" }); derr("what failed", error, ctx)
function dlog(text, level = "info", ctx) { return Debug.log(text, level, ctx); }
function derr(what, error, ctx) {
  const reason = error ? (error?.message || String(error)) : "";
  return Debug.log(`${what}${reason ? `: ${reason}` : ""}`, "error", { ...(errorCtx(error) || {}), ...(ctx || {}) });
}
window.addEventListener("error", e => derr(`Uncaught ${e.message || "error"} @ ${String(e.filename || "").split("/").pop()}:${e.lineno || 0}:${e.colno || 0}`, e.error));
window.addEventListener("unhandledrejection", e => derr("Unhandled promise rejection", e.reason));
// Anything that used to land in the browser console lands here too (the console still gets it).
for (const [method, level] of [["warn", "warn"], ["error", "error"]]) {
  const original = console[method]?.bind(console);
  console[method] = (...args) => { try { Debug.log(`console.${method}: ${args.map(a => typeof a === "string" ? a : a instanceof Error ? `${a.name}: ${a.message}` : (() => { try { return JSON.stringify(a); } catch { return String(a); } })()).join(" ")}`.slice(0, 1500), level); } catch {} original?.(...args); };
}
// Download the logs as JSON: which = "debug" | "status" | "all". Both logs are newest first.
function downloadLogs(which = "all") {
  const meta = { app: NOTCH_APP, exportedAt: new Date().toISOString(), page: location.href, userAgent: navigator.userAgent, order: "newest-first", maxEntries: LOG_MAX };
  const status = Activity.history();
  const data = which === "debug" ? { ...meta, debug: { count: Debug.entries.length, entries: Debug.entries } }
    : which === "status" ? { ...meta, status: { count: status.length, entries: status } }
    : { ...meta, status: { count: status.length, entries: status }, debug: { count: Debug.entries.length, entries: Debug.entries } };
  const name = `${NOTCH_APP}-${which}-log-${new Date().toISOString().replace(/[:.]/g, "-")}.json`;
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }));
  const a = document.createElement("a"); a.href = url; a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
  dlog(`downloaded ${name}`, "ok", { which, status: status.length, debug: Debug.entries.length });
  return name;
}

const Activity = (() => {
  // ONE notch, shown as a single small circle at rest (it never takes over the top of the page).
  //   - rest      : a small smoked-glass circle
  //   - one status: the circle widens into a pill; two statuses (or the opened details) = rounded card
  //   - tap it    : opens the details panel; tap again / Esc / click outside closes it
  // A second notch (Debug) is reached with the stepper under the circle. Both keep updating while the other is showing.
  const tasks = new Map();           // id -> { label, detail, done, total, started, expires }
  const history = [];                // newest first: { n, at, type, text, ms?, ctx? } - up to LOG_MAX, shown when the notch is opened
  const HISTORY_MAX = LOG_MAX;
  const PAGE = 200;                  // lines drawn per "Show more" step (all entries are kept and downloadable)
  let dbgShown = PAGE, histShown = 40, statusSeq = 0, statusLoaded = false, statusPersistWarned = false, lastView = -1;
  let flashMsg = null, flashTimer = null, el = null, dock = null, seq = 0, open = false, tick = null, view = 0, stepper = null, dbgTimer = 0, lastState = "", lastRaise = 0;
  const unread = [false, false];
  let dbgFlash = null, dbgFlashTimer = 0, dragging = false, avoidTimer = 0;
  // Position: h = l | c | r, v = t | m | b; dx / dy = distance from that edge. The screen centre is not a spot.
  // A hand-placed notch is kept in localStorage and no longer dodges until "Auto position".
  const M = 10, SNAP_EDGE = 90, HOLD_MS = 300, POS_KEY = `statusNotch:${NOTCH_APP}:pos`;
  const DEFAULT_POS = { h: "c", v: "t", dx: M, dy: M };   // top middle
  let pref = { ...DEFAULT_POS }, pinned = false, cur = pref;
  try {
    const s = JSON.parse(localStorage.getItem(POS_KEY) || "null");
    if (s && ["l", "c", "r"].includes(s.h) && ["t", "m", "b"].includes(s.v) && !(s.h === "c" && s.v === "m")) {
      pref = { h: s.h, v: s.v, dx: M, dy: s.v === "m" || s.h === "c" ? M : Math.max(M, +s.dy || M) }; pinned = true; cur = pref;
    }
  } catch {}
  try { view = Number(sessionStorage.getItem(VIEW_KEY)) === 1 ? 1 : 0; } catch {}
  const ICON = { success: _notchIcon("check"), error: _notchIcon("warning"), info: _notchIcon("info") };
  const DEFAULT_DETAIL = "This is running in the background. You can keep using the page.";

  // One format for every counted job: "12/340 analysing". Unknown total -> custom text or the bare label.
  const fmt = t => t.text || (t.total ? `${t.done}/${t.total} ${t.label}` : t.label);
  const cap = x => String(x || "").replace(/^./, c => c.toUpperCase());
  const clock = t => new Date(t).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  const span = ms => ms < 1000 ? "<1s" : ms < 60000 ? `${Math.round(ms / 1000)}s` : `${Math.floor(ms / 60000)}m ${Math.round(ms % 60000 / 1000)}s`;
  let saveTimer = 0;
  const saveStatus = () => {
    if (!statusLoaded || saveTimer) return;
    saveTimer = setTimeout(async () => {
      saveTimer = 0;
      try { await LogDB.set("status", history); }
      catch (e) { if (!statusPersistWarned) { statusPersistWarned = true; dlog(`status log could not be saved to IndexedDB (kept in memory only): ${e?.name || ""} ${e?.message || e}`, "warn"); } }
    }, 800);
  };
  const log = (type, text, ms, ctx) => {
    const entry = { n: ++statusSeq, at: Date.now(), type, text: String(text) };
    if (ms !== undefined) entry.ms = ms;
    const c = compactCtx(ctx); if (c !== undefined) entry.ctx = c;
    history.unshift(entry); if (history.length > HISTORY_MAX) history.length = HISTORY_MAX;
    saveStatus();
    if (view !== 0) mark(0);
    return entry;
  };
  LogDB.get("status").then(saved => { if (Array.isArray(saved)) { history.push(...saved); if (history.length > HISTORY_MAX) history.length = HISTORY_MAX; statusSeq = Math.max(statusSeq, ...saved.slice(0, 50).map(x => x?.n || 0)); } })
    .catch(e => dlog(`earlier status log could not be loaded: ${e?.name || ""} ${e?.message || e}`, "warn"))
    .finally(() => { statusLoaded = true; saveStatus(); if (el) render(); });

  // ── Pasito stepper (fluid pill: stretches over both dots, then settles) ────────────────────────────────
  function buildStepper() {
    const root = document.createElement("div");
    root.className = "notch-stepper";
    const wrap = document.createElement("div");
    wrap.className = "pasito";
    const slots = ["Status", "Debug"].map((label, i) => {
      const s = document.createElement("div");
      s.className = "pasito-slot"; s.setAttribute("role", "button"); s.setAttribute("aria-label", `${label} notch`); s.title = label; s.tabIndex = 0;
      s.innerHTML = '<div class="pasito-dot"></div>';
      s.addEventListener("click", e => { e.stopPropagation(); if (swallowClick()) return; setView(i); });
      s.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setView(i); } });
      wrap.appendChild(s);
      return s;
    });
    const ind = document.createElement("div");
    ind.className = "pasito-ind";
    wrap.appendChild(ind);
    root.appendChild(wrap);
    const L = 20; let shown = view, timer = 0;
    const place = (a, b) => { const lo = Math.min(a, b), hi = Math.max(a, b); ind.style.left = `${lo * L}px`; ind.style.width = `${(hi - lo + 1) * L}px`; };
    place(view, view);
    return {
      root, slots,
      set(n) { if (n === shown) return; const prev = shown; shown = n; clearTimeout(timer); place(prev, n); timer = setTimeout(() => place(n, n), 130); },
      mark(i, on) { slots[i].classList.toggle("unread", on); }
    };
  }
  // ── Position: apply, animate, dodge, drag ──────────────────────────────────────────────────────────────
  const sameAt = (a, b) => a && b && a.h === b.h && a.v === b.v && a.dx === b.dx && a.dy === b.dy;
  function applyPos(p) {
    cur = p; dock.dataset.h = p.h; dock.dataset.v = p.v;
    const sa = side => `env(safe-area-inset-${side},0px)`;
    // centred axes pin both sides and let auto margins centre the max-content dock
    dock.style.left = p.h === "l" ? `calc(${sa("left")} + ${p.dx}px)` : p.h === "c" ? sa("left") : "auto";
    dock.style.right = p.h === "r" ? `calc(${sa("right")} + ${p.dx}px)` : p.h === "c" ? sa("right") : "auto";
    dock.style.top = p.v === "t" ? `calc(${sa("top")} + ${p.dy}px)` : p.v === "m" ? sa("top") : "auto";
    dock.style.bottom = p.v === "b" ? `calc(${sa("bottom")} + ${p.dy}px)` : p.v === "m" ? sa("bottom") : "auto";
    dock.style.margin = `${p.v === "m" ? "auto" : "0"} ${p.h === "c" ? "auto" : "0"}`;
  }
  function moveTo(p, animate) {   // jump to the new anchors, then slide from where it was
    if (!dock) return;
    const before = dock.getBoundingClientRect();
    applyPos(p);
    if (!animate) return;
    const after = dock.getBoundingClientRect(), dx = before.left - after.left, dy = before.top - after.top;
    if (Math.abs(dx) < 1 && Math.abs(dy) < 1) return;
    dock.style.transition = "none"; dock.style.transform = `translate(${dx}px,${dy}px)`; void dock.offsetWidth;
    dock.style.transition = "transform .26s cubic-bezier(.2,.9,.25,1)"; dock.style.transform = "";
    setTimeout(() => { dock.style.transition = ""; }, 320);
  }
  const rectFor = (p, w, h) => {
    const vw = window.innerWidth, vh = window.innerHeight;
    const left = p.h === "r" ? vw - p.dx - w : p.h === "c" ? (vw - w) / 2 : p.dx;
    const top = p.v === "b" ? vh - p.dy - h : p.v === "m" ? (vh - h) / 2 : p.dy;
    return { left, top, right: left + w, bottom: top + h };
  };
  const hit = (a, b) => a.left < b.right + 4 && a.right > b.left - 4 && a.top < b.bottom + 4 && a.bottom > b.top - 4;
  // Tappable things the notch must not sit on. Big containers are ignored.
  const OBSTACLES = 'button, a[href], input, select, summary, label, [role="button"], [onclick], [class*="btn"], [class*="button"]';
  function obstacles() {
    const vw = window.innerWidth, vh = window.innerHeight, out = [];
    document.querySelectorAll(OBSTACLES).forEach(n => {
      if (dock.contains(n)) return;
      const r = n.getBoundingClientRect();
      if (r.width < 4 || r.height < 4 || r.right <= 0 || r.bottom <= 0 || r.left >= vw || r.top >= vh) return;
      if (r.width > vw * 0.6 || r.height > vh * 0.3) return;
      const cs = getComputedStyle(n);
      if (cs.visibility === "hidden" || cs.display === "none" || Number(cs.opacity) === 0 || cs.pointerEvents === "none") return;
      out.push(r);
    });
    return out;
  }
  function findFree(pf, w, h, obs) {
    const vh = window.innerHeight, pr = rectFor(pf, w, h);
    let best = null, bd = Infinity;
    const tryAt = c => {
      const rc = rectFor(c, w, h);
      if (obs.some(o => hit(rc, o))) return;
      const d = Math.hypot(rc.left - pr.left, rc.top - pr.top);
      if (d < bd) { bd = d; best = c; }
    };
    for (const hh of ["l", "r"]) for (const vv of ["t", "b"]) for (let dy = M; dy <= vh - h - M; dy += 20) tryAt({ h: hh, v: vv, dx: M, dy });
    tryAt({ h: "c", v: "t", dx: M, dy: M }); tryAt({ h: "c", v: "b", dx: M, dy: M });
    return best;
  }
  function avoid() {
    if (!dock || dragging || open || pinned || document.hidden) return;
    const w = dock.offsetWidth, h = dock.offsetHeight;
    if (!w || !h) return;
    const obs = obstacles(), free = p => !obs.some(o => hit(rectFor(p, w, h), o));
    let target = pref;
    if (!free(pref)) target = free(cur) ? cur : (findFree(pref, w, h, obs) || pref);
    if (!sameAt(target, cur)) moveTo(target, true);
  }
  function queueAvoid() { clearTimeout(avoidTimer); avoidTimer = setTimeout(avoid, 120); }
  function clampPinned() {   // keep a hand-placed notch on screen after a resize / rotation
    if (!pinned || !dock || pref.v === "m" || pref.h === "c") return;
    const maxDy = Math.max(M, window.innerHeight - dock.offsetHeight - M);
    if (pref.dy > maxDy) { pref = { ...pref, dy: maxDy }; moveTo(pref, false); }
  }
  let grab = { x: 0, y: 0, w: 0, h: 0 };
  function beginDrag(cx, cy) {
    const r = dock.getBoundingClientRect();
    grab = { x: cx - r.left, y: cy - r.top, w: r.width, h: r.height };
    dragging = true; dock.classList.add("dragging");
    Object.assign(dock.style, { transition: "none", transform: "", margin: "0", left: `${r.left}px`, top: `${r.top}px`, right: "auto", bottom: "auto" });
    try { navigator.vibrate?.(12); } catch {}
  }
  function dragMove(cx, cy) {
    dock.style.left = `${Math.max(0, Math.min(window.innerWidth - grab.w, cx - grab.x))}px`;
    dock.style.top = `${Math.max(0, Math.min(window.innerHeight - grab.h, cy - grab.y))}px`;
  }
  // Magnets: corners, top / bottom centre, left / right middle. Along a side edge it slides freely.
  function snapFor(r) {
    const vw = window.innerWidth, vh = window.innerHeight;
    const cx = r.left + r.width / 2, cy = r.top + r.height / 2, dTop = r.top, dBot = vh - r.bottom;
    const nearV = Math.min(dTop, dBot) < SNAP_EDGE;
    if (nearV && Math.abs(cx - vw / 2) < Math.max(56, vw * 0.16)) return { h: "c", v: dTop < dBot ? "t" : "b", dx: M, dy: M };
    const h = cx < vw / 2 ? "l" : "r";
    if (Math.abs(cy - vh / 2) < Math.max(56, vh * 0.1)) return { h, v: "m", dx: M, dy: M };
    if (nearV) return { h, v: dTop < dBot ? "t" : "b", dx: M, dy: M };
    const v = cy < vh / 2 ? "t" : "b";
    return { h, v, dx: M, dy: Math.max(M, v === "t" ? dTop : dBot) };
  }
  function endDrag() {
    const r = dock.getBoundingClientRect();
    dragging = false; dock.classList.remove("dragging"); swipedAt = Date.now();
    pref = snapFor(r); pinned = true;
    try { localStorage.setItem(POS_KEY, JSON.stringify(pref)); } catch {}
    moveTo(pref, true); render();
  }
  function autoPosition() {
    pinned = false; pref = { ...DEFAULT_POS };
    try { localStorage.removeItem(POS_KEY); } catch {}
    moveTo(pref, true); render(); queueAvoid();
  }

  // ── Gestures: swipe (opened) = switch view, hold = pick up and drag ─────────────────────────────────────
  // Move / up listeners live on window: re-rendering detaches the element the finger first touched.
  let swipedAt = 0;
  const swallowClick = () => Date.now() - swipedAt < 400;
  function enableGestures(node) {
    node.addEventListener("pointerdown", e => {
      if (e.pointerType === "mouse" && e.button !== 0) return;
      if (e.target.closest("input, textarea")) return;
      const id = e.pointerId, sx = e.clientX, sy = e.clientY;
      const mouseInLog = e.pointerType === "mouse" && !!e.target.closest(".dbg-log");
      const canHold = !mouseInLog && !e.target.closest("[data-notch-close]") && (!open || !!e.target.closest(".notch-row, .notch-stepper"));
      let mode = "wait", holdT = 0;
      const cleanup = () => { clearTimeout(holdT); window.removeEventListener("pointermove", move); window.removeEventListener("pointerup", end); window.removeEventListener("pointercancel", end); };
      const move = ev => {
        if (ev.pointerId !== id) return;
        if (mode === "drag") return dragMove(ev.clientX, ev.clientY);
        const dx = ev.clientX - sx, dy = ev.clientY - sy;
        if (Math.hypot(dx, dy) > 8) clearTimeout(holdT);
        if (open && !mouseInLog && Math.abs(dx) >= 36 && Math.abs(dx) >= Math.abs(dy) * 1.5) {
          swipedAt = Date.now(); cleanup();
          const next = Math.max(0, Math.min(1, view + (dx < 0 ? 1 : -1)));
          if (next !== view) setView(next);
        }
      };
      const end = ev => { if (ev.pointerId !== id) return; if (mode === "drag") endDrag(); cleanup(); };
      if (canHold) holdT = setTimeout(() => { mode = "drag"; beginDrag(sx, sy); }, HOLD_MS);
      window.addEventListener("pointermove", move);
      window.addEventListener("pointerup", end);
      window.addEventListener("pointercancel", end);
    });
    node.addEventListener("contextmenu", e => { if (e.pointerType === "touch" || dragging) e.preventDefault(); });
    window.addEventListener("touchmove", e => { if (dragging && e.cancelable) e.preventDefault(); }, { passive: false });
  }
  // The stepper only exists while open; closed, an amber dot says the other view has news.
  function syncUnread() { el?.classList.toggle("has-unread", !open && unread.some((u, i) => u && i !== view)); }
  function mark(i) { if (!unread[i]) { unread[i] = true; stepper?.mark(i, true); syncUnread(); } }
  function setView(i) {
    view = i; unread[i] = false; stepper.mark(i, false); stepper.set(i);
    try { sessionStorage.setItem(VIEW_KEY, String(i)); } catch {}
    render();
  }

  function host() {
    if (el) return el;
    dock = document.createElement("div");
    dock.id = "notchDock"; dock.setAttribute("popover", "manual");   // top layer: stays visible above open dialogs
    el = document.createElement("div");
    el.id = "statusNotch"; el.className = "status-notch"; el.setAttribute("role", "status"); el.setAttribute("aria-live", "polite");
    stepper = buildStepper();
    dock.append(el, stepper.root);
    applyPos(cur);
    enableGestures(dock);
    el.addEventListener("click", e => {
      if (swallowClick()) return;                                      // a swipe / drag must not also toggle the notch
      if (e.target.closest("[data-notch-close]")) return setOpen(false);
      if (e.target.closest("[data-notch-unpin]")) return autoPosition();
      if (e.target.closest("[data-notch-dismiss]")) { flashMsg = null; clearTimeout(flashTimer); render(); return; }
      const copyBtn = e.target.closest("[data-log-copy]");
      if (copyBtn) { copyLog(copyBtn); return; }
      const dlBtn = e.target.closest("[data-log-dl]");
      if (dlBtn) { try { downloadLogs(dlBtn.dataset.logDl); } catch (err) { derr("log download failed", err); toast(`Log download failed: ${err?.message || err}`, "error"); } return; }
      const moreBtn = e.target.closest("[data-log-more]");
      if (moreBtn) { if (moreBtn.dataset.logMore === "debug") dbgShown += PAGE; else histShown += PAGE; render(); return; }
      if (e.target.closest("[data-dbg-clear]")) { Debug.clear(); dbgShown = PAGE; return; }
      if (e.target.closest("[data-hist-clear]")) { history.length = 0; histShown = 40; saveStatus(); render(); return; }
      if (e.target.closest(".notch-details") && !e.target.closest(".notch-hint")) return;   // reading the panel must not close it
      setOpen(!open);
    });
    // pointerdown, not click: a touch that focuses a field never delivers a click. The touch still goes through.
    document.addEventListener("pointerdown", e => { if (open && dock && !dock.contains(e.target)) setOpen(false); }, true);
    // fullscreen enters the top layer after the popover, so re-open it to stay above
    const reraise = () => { if (dragging) return; try { if (dock.matches(":popover-open")) dock.hidePopover(); dock.showPopover(); } catch {} queueAvoid(); };
    document.addEventListener("fullscreenchange", () => { reraise(); setTimeout(reraise, 250); });
    window.addEventListener("resize", () => { clampPinned(); queueAvoid(); });
    window.addEventListener("scroll", queueAvoid, true);
    setInterval(queueAvoid, 900);   // panels open / close without events
    document.addEventListener("keydown", e => { if (open && e.key === "Escape") setOpen(false); });
    document.body.append(dock);
    try { dock.showPopover?.(); } catch {}
    Debug.subscribe(e => {
      // closed, warnings and errors flash on the same notch (toasts already show themselves)
      if (e && (e.level === "warn" || e.level === "error") && !String(e.text).startsWith("toast ")) {
        dbgFlash = { level: e.level, text: e.text }; clearTimeout(dbgFlashTimer);
        dbgFlashTimer = setTimeout(() => { dbgFlash = null; render(); queueAvoid(); }, e.level === "error" ? 7000 : 3600);
        if (!open && !dbgTimer) dbgTimer = setTimeout(() => { dbgTimer = 0; render(); }, 120);
      }
      if (e && view !== 1) return mark(1);
      if (!open) return;
      if (!dbgTimer) dbgTimer = setTimeout(() => { dbgTimer = 0; render(); }, 120); });
    return el;
  }
  async function copyLog(btn) {
    const which = btn.dataset.logCopy, label = btn.textContent;
    const text = which === "status" ? history.map(h => `${clock(h.at)} ${String(h.type).toUpperCase().padEnd(7)} #${h.n} ${h.text}${h.ms !== undefined ? ` (took ${span(h.ms)})` : ""}${h.ctx ? ` ${JSON.stringify(h.ctx).slice(0, 2000)}` : ""}`).join("\n") : Debug.text();
    try { await navigator.clipboard.writeText(text); btn.textContent = "Copied"; } catch (err) { btn.textContent = "Copy failed"; derr("copying the log failed", err); }
    setTimeout(() => { btn.textContent = label; }, 1400);
  }
  function setOpen(value) {
    open = value; clearInterval(tick); tick = null;
    if (open) { unread[view] = false; stepper.mark(view, false); tick = setInterval(render, 1000); }   // keeps elapsed times live
    render();
    if (!open) queueAvoid();
  }
  function sweep() { const now = Date.now(); for (const [id, t] of tasks) if (t.expires && t.expires < now) tasks.delete(id); }

  const ctxText = (ctx, n = 320) => { if (ctx === undefined) return ""; try { const t = JSON.stringify(ctx); return t.length > n ? `${t.slice(0, n)}…` : t; } catch { return ""; } };
  const dlRow = which => `<button type="button" class="notch-dismiss" data-log-dl="${which}">${which === "all" ? "Download all JSON" : `Download ${which} JSON`}</button>`;
  function detailsHTML(list) {
    const now = Date.now();
    const running = list.length ? list.slice().reverse().map(t => {
      const pct = t.total ? Math.min(100, Math.round(t.done / t.total * 100)) : null;
      return `<div class="notch-item"><div class="notch-item-head">${loadingBars()}<b>${esc(cap(t.label))}</b><small>${span(now - t.started)}</small></div><p>${esc(t.detail || DEFAULT_DETAIL)}</p>${t.total ? `<div class="notch-progress"><i style="width:${pct}%"></i></div><small>${esc(fmt(t))} · ${pct}%</small>` : (t.text ? `<small>${esc(t.text)}</small>` : "")}</div>`;
    }).join("") : `<p class="notch-empty">Nothing is running right now.</p>`;
    const shown = history.slice(0, histShown);
    const recent = shown.length ? shown.map(h => `<div class="notch-log ${h.type}"><em class="notch-ico">${ICON[h.type] || "i"}</em><span>${esc(h.text)}${h.ms !== undefined ? ` · took ${span(h.ms)}` : ""}${h.ctx ? `<code class="notch-ctx">${esc(ctxText(h.ctx))}</code>` : ""}</span><small>${clock(h.at)}</small></div>`).join("") : `<p class="notch-empty">No recent activity.</p>`;
    const more = history.length > histShown ? `<button type="button" class="notch-dismiss dbg-more" data-log-more="status">Show ${Math.min(PAGE, history.length - histShown)} older (${history.length - histShown} hidden)</button>` : "";
    return `<div class="notch-details"><div class="notch-section"><h4>Running now</h4>${running}</div><div class="notch-section"><h4>Recent activity · ${history.length}/${HISTORY_MAX} · newest first</h4>${recent}${more}</div><div class="dbg-actions">${flashMsg ? `<button type="button" class="notch-dismiss" data-notch-dismiss>Dismiss message</button>` : ""}<button type="button" class="notch-dismiss" data-log-copy="status">Copy status</button>${dlRow("status")}${dlRow("all")}${history.length ? `<button type="button" class="notch-dismiss" data-hist-clear>Clear history</button>` : ""}${pinned ? `<button type="button" class="notch-dismiss" data-notch-unpin>Auto position</button>` : ""}</div><p class="notch-hint">Tap the bar again or press Esc to close · swipe to switch · hold to move</p></div>`;
  }
  const levelClass = l => l === "error" ? "error" : l === "ok" ? "success" : "";
  function debugHTML() {
    const lines = Debug.entries.slice(0, dbgShown);
    const more = Debug.entries.length > dbgShown ? `<button type="button" class="notch-dismiss dbg-more" data-log-more="debug">Show ${Math.min(PAGE, Debug.entries.length - dbgShown)} older (${Debug.entries.length - dbgShown} hidden)</button>` : "";
    return `<div class="notch-details"><div class="notch-section"><h4>Debug log · ${Debug.entries.length}/${LOG_MAX} lines · newest first</h4><div class="dbg-log">${lines.map(e => `<div class="dbg-line ${e.level}">${esc(Debug.line(e))}</div>`).join("") || `<p class="notch-empty">Nothing logged yet.</p>`}${more}</div></div><div class="dbg-actions"><button type="button" class="notch-dismiss" data-log-copy="debug">Copy log</button>${dlRow("debug")}${dlRow("all")}<button type="button" class="notch-dismiss" data-dbg-clear>Clear</button>${pinned ? `<button type="button" class="notch-dismiss" data-notch-unpin>Auto position</button>` : ""}</div><p class="notch-hint">Tap the bar again or press Esc to close · swipe to switch · hold to move</p></div>`;
  }

  function render() {
    sweep();
    if (!document.body) return;               // called from <head>: mount() draws it later
    const node = host();
    const list = [...tasks.values()];
    let html, multi, idle = false;
    // Newest entries are on top. Keep the reader where they were (and stay glued to the top if they are at the top).
    const grab = sel => { const x = node.querySelector(sel); return x && lastView === view ? { top: x.scrollTop, h: x.scrollHeight } : null; };
    const saved = { log: grab(".dbg-log"), det: grab(".notch-details") };
    const head = title => `<div class="notch-row head"><span class="notch-text">${title}</span></div>`;
    const row = (type, text) => `<div class="notch-row ${type}"><em class="notch-ico">${ICON[type] || ICON.info}</em><span class="notch-text">${esc(text)}</span></div>`;
    if (open) {
      html = view === 1 ? head("Debug") + debugHTML() : head("Activity") + detailsHTML(list);
      multi = true;
    } else {
      // closed: one receiver for jobs, notifications and warnings, whichever view is selected
      const main = list[list.length - 1];
      const pct = main && main.total ? Math.min(100, Math.round(main.done / main.total * 100)) : null;
      const rows = (main ? 1 : 0) + (flashMsg ? 1 : 0) + (dbgFlash ? 1 : 0);
      idle = !rows;
      html =
        (main ? `<div class="notch-row running">${loadingBars()}<span class="notch-text">${esc(fmt(main))}</span>${list.length > 1 ? `<b class="notch-more">+${list.length - 1}</b>` : ""}${pct !== null ? `<span class="notch-bar" aria-hidden="true"><i style="width:${pct}%"></i></span>` : ""}</div>` : "") +
        (flashMsg ? row(flashMsg.type, flashMsg.text) : "") +
        (dbgFlash ? row(dbgFlash.level, dbgFlash.text) : "") +
        (idle ? `<div class="notch-row idle" aria-label="Notch"></div>` : "");
      multi = rows > 1;
    }
    node.innerHTML = html;
    if (open) node.querySelector(".notch-row")?.insertAdjacentHTML("beforeend", `<button type="button" class="notch-close" data-notch-close aria-label="Close">${_notchIcon("close")}</button>`);
    stepper.root.classList.toggle("show", open);
    syncUnread();
    // One status = pill. Two stacked statuses (or the opened details) = 10px corners, never a pill.
    node.classList.toggle("multi", multi);
    node.classList.toggle("expanded", open);
    node.classList.toggle("idle", idle);
    node.setAttribute("aria-expanded", String(open));
    node.classList.add("show");
    // The circle visibly grows into a pill / card (and shrinks back) whenever the state changes.
    const state = `${view}:${idle ? "rest" : open ? "open" : multi ? "stack" : "pill"}`;
    if (state !== lastState) { if (lastState) { node.classList.remove("pop"); void node.offsetWidth; node.classList.add("pop"); queueAvoid(); } lastState = state; }
    for (const [sel, sv] of [[".dbg-log", saved.log], [".notch-details", saved.det]]) {
      const x = node.querySelector(sel);
      if (x && sv) x.scrollTop = sv.top > 4 ? sv.top + (x.scrollHeight - sv.h) : 0;
    }
    lastView = view;
    try {
      if (!dock.matches(":popover-open")) dock.showPopover?.();
      else if (Date.now() - lastRaise > 800 && document.querySelector("dialog[open]")) { lastRaise = Date.now(); dock.hidePopover?.(); dock.showPopover?.(); }   // keep it above dialogs opened later
    } catch {}
  }
  return {
    mount() { render(); queueAvoid(); },
    open() { setOpen(true); },
    close() { setOpen(false); },
    start(label, detail) { const id = ++seq; tasks.set(id, { label, detail, done: 0, total: 0, started: Date.now() }); dlog(`task start · ${label}`, "trace"); render(); return id; },
    update(id, label, done, total, detail) { const t = tasks.get(id); if (!t) return; if (label) t.label = label; if (detail !== undefined) t.detail = detail; if (done !== undefined) t.done = done; if (total !== undefined) t.total = total; render(); },
    end(id, error) { const t = tasks.get(id); if (tasks.delete(id)) { if (t && !t.expires) { const name = t.label.replace(/…$/, ""); log(error ? "error" : "success", error ? `${name} failed: ${error.message || error}` : name, Date.now() - t.started); dlog(`task done · ${t.label} (${span(Date.now() - t.started)})`, "trace"); } render(); } },
    // Progress reported by long loops that cannot hold a handle (e.g. file analysis). Expires if updates stop.
    // `label` is a lowercase gerund ("analysing", "scanning"); the notch shows "done/total label".
    progress(key, label, done, total, text) {
      const id = `p:${key}`;
      const prev = tasks.get(id);
      tasks.set(id, { label, done, total: total || 0, text, started: prev?.started || Date.now(), detail: prev?.detail, expires: Date.now() + 20000 }); render();
    },
    clearProgress(key) { if (tasks.delete(`p:${key}`)) render(); },
    history: () => history,
    flash(text, type = "info", ctx) {
      flashMsg = { text: String(text || ""), type };
      log(type, flashMsg.text, undefined, ctx);
      dlog(`toast ${type} · ${text}`, type === "error" ? "error" : "trace", ctx);
      clearTimeout(flashTimer);
      flashTimer = setTimeout(() => { flashMsg = null; render(); }, type === "error" ? 7000 : 3600);
      render();
    }
  };
})();
// Always on: the notch exists from the first moment, as a small smoked-glass circle until there is something to say.
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => Activity.mount()); else Activity.mount();

function toast(message, type = "info", ctx) { Activity.flash(message, type, ctx); }

// The one loader used everywhere: three softly pulsing bars (colour follows the surrounding text colour).
function loadingBars() { return '<span class="loading-bars" aria-hidden="true"><i class="loading-bar"></i><i class="loading-bar"></i><i class="loading-bar"></i></span>'; }

// Live progress for hot loops. Call set(done, total) as often as you like: the screen is painted at most
// once per frame but ALWAYS with the newest numbers (trailing edge), so a slow or stalled file can never
// leave the counter behind. A timer backs up requestAnimationFrame, which pauses in background tabs.
//   const p = liveProgress("analysis", "analysing", (done, total) => { ...update inline pane... });
//   p.set(done, total);   p.stop();
function liveProgress(key, label, onPaint) {
  let done = 0, total = 0, text, raf = 0, timer = 0, alive = true;
  const paint = () => {
    cancelAnimationFrame(raf); clearTimeout(timer); raf = timer = 0;
    if (!alive) return;
    Activity.progress(key, label, done, total, text);
    try { onPaint?.(done, total, text); } catch (e) { derr("progress paint failed", e); }
  };
  const schedule = () => { if (!alive || raf || timer) return; raf = requestAnimationFrame(paint); timer = setTimeout(paint, 90); };
  return {
    set(d, t, customText) { done = d; if (t !== undefined) total = t; text = customText; schedule(); },
    flush() { paint(); },
    stop() { alive = false; cancelAnimationFrame(raf); clearTimeout(timer); Activity.clearProgress(key); }
  };
}

// Hands the thread back so the browser can paint, at most once per `ms`. Use inside long async loops:
//   const y = yieldIfDue(); if (y) await y;
let _lastYield = 0;
function yieldIfDue(ms = 24) {
  const now = performance.now();
  if (now - _lastYield < ms) return null;
  _lastYield = now;
  return new Promise(resolve => {
    let fin = false; const go = () => { if (!fin) { fin = true; resolve(); } };
    requestAnimationFrame(() => setTimeout(go, 0));
    setTimeout(go, 50);   // rAF is paused in hidden tabs
  });
}

// Run any async action with a live status line. Use for every refresh / check / request.
async function runTask(label, fn) {
  const id = Activity.start(label);
  try { return await fn(id); }
  catch (error) { Activity.end(id, error); derr(`${label} failed`, error); throw error; }
  finally { Activity.end(id); }   // no-op if already ended
}

const api = { toast, runTask, liveProgress, yieldIfDue, dlog, derr, downloadLogs, loadingBars, Activity, Debug };
window.StatusNotch = api;
Object.assign(window, api);
})();
