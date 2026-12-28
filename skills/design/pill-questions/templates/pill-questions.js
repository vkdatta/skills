/* Pill Questions: a connected pill of questions. Each segment opens a stacked menu with a typed
   answer, options (radio, checkbox or plain rows), an optional date picker and follow-up questions.

   const pq = PillQuestions.mount(element, {
     questions: [
       { label: "Year", question: "Which year?", rule: "A 4-digit year", ok: PillQuestions.rules.year,
         options: ["2026", "2025", ["Older", ["2024", "2023"], "What held it over?"]] },
       { label: "Due", type: "date", question: "When is it due?", rule: "yyyy-mm-dd or pick one",
         ok: PillQuestions.rules.date(["Today", "Tomorrow"]), options: ["Today", "Tomorrow"] }
     ],
     onChange: (answers, changed) => {}      // optional
   });
   pq.answers()     every question: { label, state: "empty" | "answered" | "invalid", picks, typed, follow }
   pq.reset()       clear all answers      pq.open("Year")   open a segment by label
   pq.destroy()     remove the pill (call it from a framework's unmount hook)

   Options are a string (a row you pick) or [name, children, followUp] (a row that opens a deeper menu).
   followUp is a string, or { ask, rule, ok } for its own validation. ok(text) returns true or false.

   PillQuestions.setOptionStyle("radio" | "checkbox" | "none")   how option rows are shown
   PillQuestions.rules       any, words, year, date(extraWords)
   PillQuestions.strings     every visible text; change before mount() to translate

   Motion was measured from a reference recording: do not retune it.
   A card changes height in 360ms on cubic-bezier(.4,0,.2,1); old content fades out (30ms delay, 110ms),
   then new content fades in (120ms delay, 200ms). */
(function () {
  "use strict";
  if (window.PillQuestions) return;

  /* ---------- rules and text ---------- */
  const pad = n => String(n).padStart(2, "0");
  const iso = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const parseIso = v => {
    const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(v || "");
    if (!m) return null;
    const d = new Date(+m[1], +m[2] - 1, +m[3]);
    return iso(d) === v ? d : null;
  };
  const rules = {
    any: v => v.length > 0,
    words: v => /^\p{L}[\p{L} .'-]*$/u.test(v),
    year: v => /^(19|20)\d\d$/.test(v),
    date: (extra = []) => v => !!parseIso(v) || extra.includes(v)
  };
  const strings = {
    answered: "Answered", invalid: "! Invalid", type: "Type an answer", current: "Current: ",
    datePlaceholder: "yyyy-mm-dd", subRule: "Words only, no numbers", backTo: "Back to ",
    expand: "Expand menu", shrink: "Shrink menu", open: "Open menu",
    prevMonth: "Previous month", nextMonth: "Next month"
  };

  /* ---------- constants and shared state ---------- */
  const G = 6, E = 8; // gap from the pill, gap from the screen edge
  const DUR = 360, EASE = "cubic-bezier(.4,0,.2,1)";
  const FADE_OUT = { delay: 30, duration: 110, easing: "linear" };
  const FADE_IN = { delay: 120, duration: 200, easing: "cubic-bezier(0,0,.2,1)" };
  const motionOK = () => !matchMedia("(prefers-reduced-motion:reduce)").matches;

  let owner = null, stack = [], area = null, big = false, kbd = false, style = "radio", wired = false;
  const allSegs = [];
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const icon = d => `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; };
  const lastOf = k => k.split("/").pop();
  const vw = () => document.documentElement.clientWidth;
  const vh = () => window.visualViewport ? visualViewport.height : innerHeight;
  const clamp = (v, min, max) => Math.max(min, Math.min(v, max));

  /* ---------- geometry and motion ---------- */
  // Where a card should sit and how tall it should be right now
  function geom(m) {
    const v = window.visualViewport, r = owner.getBoundingClientRect();
    let top = (v ? v.offsetTop : 0) + E, bottom = top + vh() - 2 * E;
    if (area.up) bottom = Math.min(bottom, r.top - G); else top = Math.max(top, r.bottom + G);
    const room = bottom - top, s = m.el.style, keep = [s.height, s.maxHeight];
    s.height = ""; s.maxHeight = "";
    const natural = m.el.scrollHeight + 2; // borders
    s.height = keep[0]; s.maxHeight = keep[1];
    const h = big ? room : Math.min(natural, room);
    return { h, y: area.up ? bottom - h : top };
  }
  function apply(m, g) { m.y = g.y; m.h = g.h; }

  // The stack: every card takes the front card's height; each level behind it sits
  // 10px higher and 5% smaller, and only two levels stay visible.
  function layout() {
    const front = stack[stack.length - 1];
    stack.forEach((m, i) => {
      const back = stack.length - 1 - i, k = Math.min(back, 2);
      Object.assign(m.el.style, {
        top: front.y - k * 10 + "px",
        height: front.h + "px",
        maxHeight: front.h + "px",
        transform: `scale(${1 - k * .05})`,
        visibility: back > 2 ? "hidden" : "visible"
      });
      m.el.classList.toggle("pq-behind", back > 0);
    });
    stack.forEach((m, i) => { if (i < stack.length - 1 && m.el.scrollTop) m.el.scrollTop = 0; });
  }
  const pose = m => ({ top: m.el.style.top, height: m.el.style.height, transform: m.el.style.transform });

  // A picture of a card's content, so the old content can fade out while the box changes size
  function snapshot(from) {
    const g = from.inner.cloneNode(true);
    g.classList.add("pq-snap"); g.setAttribute("aria-hidden", "true"); g.inert = true;
    const a = from.inner.querySelectorAll("textarea"), b = g.querySelectorAll("textarea");
    a.forEach((t, i) => { b[i].value = t.value; });
    return g;
  }

  // One animation runs at a time; starting anything new finishes it first
  let running = null;
  function settle() {
    if (!running) return;
    const r = running; running = null;
    r.anims.forEach(a => a.cancel());
    r.done();
  }
  // One stack change: every card glides to its new place while the old content fades out
  // and then the new content fades in.
  function glide(moves, outEl, inEl, after) {
    moves.forEach(({ m }) => { m.el.style.maxHeight = "none"; m.el.classList.add("pq-moving"); });
    const anims = moves.map(({ m, from, to }) => m.el.animate([from, to], { duration: DUR, easing: EASE }));
    anims.push(outEl.animate([{ opacity: 1 }, { opacity: 0 }], { ...FADE_OUT, fill: "both" }));
    anims.push(inEl.animate([{ opacity: 0 }, { opacity: 1 }], { ...FADE_IN, fill: "both" }));
    const r = { anims, done: () => { moves.forEach(({ m }) => m.el.classList.remove("pq-moving")); after(); layout(); } };
    running = r;
    anims[0].onfinish = () => {
      if (running !== r) return;
      running = null; anims.forEach(a => a.cancel()); r.done();
    };
  }

  function closeFrom(depth) {
    settle();
    const gone = stack.splice(depth);
    if (!gone.length) return;
    const parent = stack[stack.length - 1];
    if (!stack.length && owner) { owner.setAttribute("aria-expanded", "false"); owner = null; }
    if (parent && gone.length === 1 && motionOK()) {
      // back one level: the card shrinks back to the parent's box and the parent's content returns
      const child = gone[0];
      parent.refresh();
      const g1 = geom(parent), before = stack.map(pose);
      const from = { top: child.y + "px", height: child.h + "px", transform: "scale(1)" };
      apply(parent, g1); layout();
      const moves = stack.map((m, i) => ({ m, from: before[i], to: pose(m) }));
      moves.push({ m: child, from, to: { top: parent.y + "px", height: parent.h + "px", transform: "scale(1)" } });
      const gh = snapshot(parent); child.el.append(gh);
      glide(moves, child.inner, gh, () => child.el.remove());
    } else {
      gone.forEach(m => m.el.remove());
      if (parent) { parent.refresh(); fit(); }
    }
    // keyboard users land back on the row they came from
    if (kbd && parent && gone[0].row) gone[0].row.focus({ preventScroll: true });
  }

  // Size the front menu: used for expand, shrink and keyboard resizes
  function fit() {
    if (!owner || !stack.length) return;
    settle();
    const front = stack[stack.length - 1];
    stack.forEach(c => { c.el.classList.toggle("pq-big", big); c.el.style.width = ""; });
    const w = front.el.offsetWidth;
    stack.forEach(c => Object.assign(c.el.style, { left: clamp(area.x, E, vw() - w - E) + "px", width: w + "px" }));
    apply(front, geom(front));
    layout();
  }

  /* ---------- answers ---------- */
  // The main answer is a typed one if there is any, otherwise the chosen option(s).
  function mainState(t) {
    if (t.typed) return t.q.ok(t.typed);
    if (t.picks.size) return [...t.picks].every(k => t.q.ok(lastOf(k)));
  }
  function read(t) {
    const all = [...t.answers.values()];
    return {
      label: t.q.label,
      state: !all.length ? "empty" : all.every(Boolean) ? "answered" : "invalid",
      picks: [...t.picks], typed: t.typed, follow: Object.fromEntries(t.texts)
    };
  }
  function paintSlot(t) {
    const all = [...t.answers.values()], has = all.length > 0, good = all.every(Boolean);
    t.querySelector(".pq-t").textContent = !has ? t.q.label : good ? strings.answered : strings.invalid;
    t.classList.toggle("pq-ok", has && good);
    t.classList.toggle("pq-bad", !good);
    t.title = has ? t.q.label + (good ? ": answered" : ": invalid") : "";
    t.setAttribute("aria-label", has ? `${t.q.label}, ${good ? "answered" : "invalid"}` : t.q.label);
    const inst = t.inst;
    if (inst.onChange) inst.onChange(inst.segs.map(read), read(t));
  }
  function syncMain(t) {
    const s = mainState(t);
    s === undefined ? t.answers.delete("main") : t.answers.set("main", s);
    paintSlot(t);
  }
  // sub-answers of branches that are no longer chosen would keep the pill invalid for nothing
  function prune(t) {
    const fulls = [...t.picks].map(k => t.q.label + "/" + k + "/");
    [...t.answers.keys()].forEach(k => {
      if (k !== "main" && !fulls.some(f => f.startsWith(k + "/"))) { t.answers.delete(k); t.texts.delete(k); }
    });
  }
  function choose(t, key) {
    if (style === "checkbox") t.picks.has(key) ? t.picks.delete(key) : t.picks.add(key);
    else t.picks = new Set([key]);
    t.typed = "";
    prune(t); syncMain(t);
  }

  /* ---------- menu pieces ---------- */
  function paintSize(b) {
    b.innerHTML = icon(big ? "M4 14h6v6M20 10h-6V4" : "M14 4h6v6M10 20H4v-6");
    b.setAttribute("aria-label", big ? strings.shrink : strings.expand);
  }
  // Expand / shrink: the card eases from its old box to its new one
  function toggleBig() {
    big = !big;
    stack.forEach(c => c.el.querySelectorAll(".pq-size").forEach(paintSize));
    const front = stack[stack.length - 1], r0 = front && front.el.getBoundingClientRect();
    fit();
    if (!front || !motionOK()) return;
    const r1 = front.el.getBoundingClientRect();
    const box = r => ({ left: r.left + "px", top: r.top + "px", width: r.width + "px", height: r.height + "px" });
    const mh = front.el.style.maxHeight;
    front.el.style.maxHeight = "none";
    front.el.classList.add("pq-moving");
    const a = front.el.animate([box(r0), box(r1)], { duration: DUR, easing: EASE });
    const end = () => { front.el.classList.remove("pq-moving"); front.el.style.maxHeight = mh; };
    a.onfinish = end; a.oncancel = end;
  }
  function sizeButton() {
    const b = el("button", "pq-size"); b.type = "button"; paintSize(b);
    b.onpointerdown = e => e.preventDefault(); // keeps the keyboard up
    b.onclick = e => { e.stopPropagation(); toggleBig(); };
    return b;
  }
  // A question with a hint and an answer box; the expand button sits at the question's edge
  function question(menu, title, rule, sz) {
    const q = el("div", "pq-q");
    q.append(el("span", "pq-ask", title), sz, el("small", "", rule));
    // tapping anywhere on the question or its hint expands or shrinks the menu
    q.onpointerdown = e => e.preventDefault(); // keeps the keyboard up
    q.onclick = e => { if (!e.target.closest(".pq-size")) toggleBig(); };
    const text = document.createElement("textarea");
    text.className = "pq-text"; text.rows = 2; text.enterKeyHint = "done"; text.setAttribute("aria-label", title);
    menu.append(q, text);
    return { hint: q.querySelector("small"), text };
  }
  // A submenu's own follow-up question
  function subQuestion(menu, depth, key, ask, sz) {
    const cfg = typeof ask === "string" ? { ask, rule: strings.subRule, ok: rules.words } : ask;
    const t = owner, { hint, text } = question(menu, cfg.ask, cfg.rule || "", sz);
    const paint = good => {
      text.className = "pq-text" + (good === undefined ? "" : good ? " pq-ok" : " pq-bad");
      hint.className = good === false ? "pq-err" : "";
    };
    text.placeholder = strings.type;
    text.value = t.texts.get(key) || ""; paint(t.answers.get(key)); // what was typed stays when you come back
    text.oninput = () => {
      const v = text.value.trim();
      if (v) { t.texts.set(key, text.value); t.answers.set(key, cfg.ok(v)); }
      else { t.texts.delete(key); t.answers.delete(key); }
      paint(t.answers.get(key)); paintSlot(t);
    };
    text.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); closeFrom(depth); } };
  }
  function mainQuestion(menu, sz) {
    const t = owner, { hint, text } = question(menu, t.q.question, t.q.rule || "", sz);
    const api = { text, onchange: null };
    const paint = api.paint = () => {
      const s = mainState(t);
      text.className = "pq-text" + (t.typed ? (s ? " pq-ok" : " pq-bad") : "");
      hint.className = s === false ? "pq-err" : "";
    };
    api.sync = () => {
      text.placeholder = t.picks.size && !t.typed
        ? strings.current + [...t.picks].map(lastOf).join(", ")
        : (t.q.type === "date" ? strings.datePlaceholder : strings.type);
      text.value = t.typed; paint();
    };
    api.sync();
    // validate on every keystroke, so there is nothing to submit
    text.oninput = () => { t.typed = text.value.trim(); syncMain(t); paint(); api.onchange && api.onchange(); };
    text.onkeydown = e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); closeFrom(0); t.focus(); } };
    return api;
  }

  // Month grid for date questions. Always 6 weeks, so the menu never changes height.
  function calendar(menu, mq) {
    const t = owner, today = new Date();
    const chosen = () => parseIso(t.typed) || [...t.picks].map(parseIso).find(Boolean) || null;
    const start = chosen() || today;
    let view = new Date(start.getFullYear(), start.getMonth(), 1);
    const wrap = el("div", "pq-cal"), head = el("div", "pq-cal-head"), title = el("span", "pq-cal-title"), grid = el("div", "pq-cal-grid");
    const nav = (step, label, path) => {
      const b = el("button", "pq-cal-nav"); b.type = "button"; b.innerHTML = icon(path); b.setAttribute("aria-label", label);
      b.onclick = () => { view = new Date(view.getFullYear(), view.getMonth() + step, 1); render(); };
      return b;
    };
    head.append(nav(-1, strings.prevMonth, "M15 6l-6 6 6 6"), title, nav(1, strings.nextMonth, "M9 6l6 6-6 6"));
    wrap.append(head, grid);
    function render() {
      title.textContent = view.toLocaleDateString(undefined, { month: "long", year: "numeric" });
      grid.textContent = "";
      "SMTWTFS".split("").forEach(d => grid.append(el("span", "pq-cal-dow", d)));
      const first = new Date(view.getFullYear(), view.getMonth(), 1 - view.getDay());
      const pick = chosen(), pickIso = pick && iso(pick), todayIso = iso(today);
      for (let i = 0; i < 42; i++) {
        const d = new Date(first.getFullYear(), first.getMonth(), first.getDate() + i), id = iso(d);
        const b = el("button", "pq-cal-day" + (d.getMonth() !== view.getMonth() ? " pq-out" : "") + (id === todayIso ? " pq-today" : "") + (id === pickIso ? " pq-sel" : ""), d.getDate());
        b.type = "button"; b.setAttribute("aria-label", d.toDateString()); b.setAttribute("aria-pressed", id === pickIso);
        b.onclick = () => { // picking a date is the same as typing it
          t.typed = id; mq.text.value = id; syncMain(t); mq.paint(); render();
        };
        grid.append(b);
      }
    }
    menu.append(wrap); render();
    mq.onchange = render;
    return { render };
  }

  function open(items, depth, row, path, ask) {
    if (depth) closeFrom(depth);
    settle();
    const menu = el("div", "pq-menu" + (depth ? " pq-sub" : "")), inner = el("div", "pq-inner");
    menu.append(inner);
    menu.setAttribute("role", "menu"); menu.style.zIndex = 2147483000 + depth;

    const sz = sizeButton(), bar = el("div", "pq-bar");
    if (depth) {
      const back = el("button", "pq-back"); back.type = "button"; back.innerHTML = icon("M6 9l6 6 6-6");
      back.setAttribute("aria-label", strings.backTo + (path.length > 1 ? path[path.length - 2] : owner.q.label));
      bar.classList.add("pq-go");
      bar.onclick = () => closeFrom(depth); // the whole top row is the back target
      bar.append(back, el("span", "pq-title", path[path.length - 1]));
      if (!ask) bar.append(sz); // no question here, so the button lives in the bar
    } else bar.append(el("span", "pq-title", owner.q.label));
    inner.append(bar);

    let mq = null, cal = null;
    if (!depth) {
      mq = mainQuestion(inner, sz);
      if (owner.q.type === "date") cal = calendar(inner, mq);
    } else if (ask) subQuestion(inner, depth, owner.q.label + "/" + path.join("/"), ask, sz);

    const rows = []; // each row knows how to repaint itself
    items.forEach(item => {
      const sub = Array.isArray(item), name = sub ? item[0] : item, here = [...path, name], key = here.join("/");
      const b = el("button", "pq-item" + (sub ? " pq-has" : ""));
      b.type = "button"; inner.append(b);
      if (style !== "none") b.append(el("span", "pq-ind" + (sub ? " pq-hide" : "")));
      b.append(el("span", "pq-name", name));
      if (sub) { const next = el("span", "pq-next"); next.innerHTML = icon("M9 6l6 6-6 6"); b.append(next); } // opens a new menu
      if (sub) {
        b.setAttribute("role", "menuitem");
        rows.push(() => b.classList.toggle("pq-on", !owner.typed && [...owner.picks].some(k => k.startsWith(key + "/"))));
        b.onclick = () => open(item[1], depth + 1, b, here, item[2]);
      } else {
        b.setAttribute("role", style === "checkbox" ? "menuitemcheckbox" : "menuitemradio");
        rows.push(() => {
          const on = !owner.typed && owner.picks.has(key);
          if (style === "checkbox") b.setAttribute("aria-checked", on ? "true" : "false");
          else on ? b.setAttribute("aria-checked", "true") : b.removeAttribute("aria-checked");
        });
        b.onclick = () => {
          const p = owner; choose(p, key);
          if (style === "checkbox") stack.forEach(m => m.refresh()); // stays open so several can be ticked
          else { closeFrom(0); p.focus(); }
        };
      }
    });
    const refresh = () => { if (mq) mq.sync(); if (cal) cal.render(); rows.forEach(f => f()); };
    refresh();
    // tapping a card behind brings it back to the front
    menu.addEventListener("click", e => {
      if (depth < stack.length - 1) { e.stopPropagation(); closeFrom(depth + 1); }
    }, true);
    document.body.append(menu);

    if (big) menu.classList.add("pq-big");
    if (!depth) { // pick the side of the pill once; the whole stack stays there
      const r = owner.getBoundingClientRect();
      const full = menu.scrollHeight + 2, below = vh() - r.bottom - G - E, above = r.top - G - E;
      area = { up: full > below && above > below, x: r.left };
    }
    const w = depth ? stack[0].el.offsetWidth : menu.offsetWidth;
    Object.assign(menu.style, { width: w + "px", left: clamp(area.x, E, vw() - w - E) + "px" });
    const m = { el: menu, inner, row, refresh, y: 0, h: 0 };
    const g = geom(m), parent = depth ? stack[depth - 1] : null;
    const before = stack.map(pose), g0 = parent && { y: parent.y, h: parent.h };
    stack.push(m); apply(m, g); layout();
    if (parent && motionOK()) {
      // forward: the new card grows out of the parent's box while the parent steps back
      const moves = stack.slice(0, -1).map((c, i) => ({ m: c, from: before[i], to: pose(c) }));
      moves.push({ m, from: { top: g0.y + "px", height: g0.h + "px", transform: "scale(1)" }, to: pose(m) });
      const gh = snapshot(parent); menu.append(gh);
      glide(moves, gh, inner, () => gh.remove());
    }
    if (kbd) menu.querySelector(".pq-item")?.focus({ preventScroll: true });
  }

  /* ---------- global wiring (once) ---------- */
  function wire() {
    if (wired) return;
    wired = true;
    addEventListener("keydown", () => { kbd = true; }, true);
    addEventListener("pointerdown", () => { kbd = false; }, true);
    addEventListener("pointerdown", e => { if (!e.target.closest(".pq-menu,.pq")) closeFrom(0); });
    addEventListener("keydown", e => {
      if (!owner || !stack.length) return;
      if (e.key === "Tab") return closeFrom(0);
      if (e.key === "Escape") { const p = owner, n = stack.length - 1; closeFrom(n); if (!n) p.focus(); return; }
      const front = stack[stack.length - 1].el, cur = document.activeElement;
      if (cur === owner && e.key === "ArrowDown") { e.preventDefault(); front.querySelector(".pq-item")?.focus(); return; }
      if (!front.contains(cur) || cur.tagName !== "BUTTON") return;
      const btns = [...front.querySelectorAll("button:not(.pq-cal-day)")], i = btns.indexOf(cur);
      if (e.key === "ArrowDown") { e.preventDefault(); btns[(i + 1) % btns.length].focus(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); btns[(i - 1 + btns.length) % btns.length].focus(); }
      else if (e.key === "ArrowRight" && cur.classList.contains("pq-has")) { e.preventDefault(); cur.click(); }
      else if (e.key === "ArrowLeft" && stack.length > 1) { e.preventDefault(); closeFrom(stack.length - 1); }
    });
    addEventListener("resize", fit);
    window.visualViewport?.addEventListener("resize", fit);
  }

  /* ---------- public API ---------- */
  function setOptionStyle(m) {
    if (!["radio", "checkbox", "none"].includes(m)) return;
    style = m; document.documentElement.dataset.pqStyle = m; closeFrom(0);
    allSegs.forEach(t => { // only checkboxes can hold several answers
      if (m !== "checkbox" && t.picks.size > 1) t.picks = new Set([[...t.picks][0]]);
      prune(t); syncMain(t);
    });
  }

  function mount(host, opts = {}) {
    const questions = opts.questions;
    if (!host || !questions || !questions.length) throw new Error("PillQuestions.mount(element, { questions }) needs an element and at least one question");
    wire();
    if (opts.optionStyle) setOptionStyle(opts.optionStyle);
    else if (!document.documentElement.dataset.pqStyle) document.documentElement.dataset.pqStyle = style;

    const inst = { host, questions, onChange: opts.onChange || null, segs: [], last: null };
    const chev = icon("M6 9l6 6 6-6");
    // .pq-t is what you see; the hidden .pq-sp copies hold the width for every state
    const seg = q => `<button class="pq-seg" type="button" aria-haspopup="menu" aria-expanded="false"><span class="pq-t">${esc(q.label)}</span>${[q.label, strings.answered, strings.invalid].map(s => `<span class="pq-sp" aria-hidden="true">${esc(s)}</span>`).join("")}</button>`;
    host.classList.add("pq");
    host.innerHTML = `<div class="pq-segs">${questions.map(seg).join("")}</div><button class="pq-chev" type="button" aria-label="${esc(strings.open)}">${chev}</button>`;
    inst.segs = [...host.querySelectorAll(".pq-seg")];

    const toggle = t => {
      const same = owner === t;
      closeFrom(0);
      if (!same) { owner = inst.last = t; t.setAttribute("aria-expanded", "true"); open(t.q.options, 0, null, []); }
    };
    inst.segs.forEach((t, i) => {
      Object.assign(t, { q: questions[i], inst, answers: new Map(), texts: new Map(), typed: "", picks: new Set() });
      t.onclick = () => toggle(t);
      t.onkeydown = e => { if (e.key === "ArrowDown" && owner !== t) { e.preventDefault(); toggle(t); } };
    });
    allSegs.push(...inst.segs);
    // chevron: close if open, else the first empty question, else the last one used
    host.querySelector(".pq-chev").onclick = () => toggle(inst.segs.includes(owner) ? owner : inst.segs.find(t => !t.answers.size) || inst.last || inst.segs[0]);

    return {
      el: host,
      answers: () => inst.segs.map(read),
      open: label => { const t = inst.segs.find(s => s.q.label === label); if (t && owner !== t) toggle(t); },
      reset: () => {
        closeFrom(0);
        inst.segs.forEach(t => { t.answers.clear(); t.texts.clear(); t.typed = ""; t.picks = new Set(); paintSlot(t); });
      },
      destroy: () => { // for framework unmount hooks
        closeFrom(0);
        inst.segs.forEach(t => { const i = allSegs.indexOf(t); if (i > -1) allSegs.splice(i, 1); });
        host.classList.remove("pq"); host.textContent = "";
      }
    };
  }

  window.PillQuestions = { mount, setOptionStyle, getOptionStyle: () => style, rules, strings, close: () => closeFrom(0) };
})();
