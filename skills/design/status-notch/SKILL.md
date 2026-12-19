---
name: status-notch
description: Add a floating status notch (messages, running jobs with progress, debug log) to a website, themed to that site, and move all toasts, alerts, snackbars and browser notifications into it. Use whenever someone asks for a status notch, a notch like Delluna's, one place for site notifications, or to replace toasts/alerts, even if they don't name this skill.
---

# Status Notch

Install the bundled notch as it is, theme it, then make it the only message displayer on the site.
The behavior is the product: do not rewrite or "simplify" `notch.js` or `notch.css`. Only `theme.css` changes per site.

## 1. Look at the site first
Find the static/public folder, the pages or layout that load on every route, the theme tokens (colors, font, light/dark switch), and every place that shows a message:

    python3 scripts/audit.py <source-dir>

## 2. Install

    python3 scripts/install.py <static-dir>

Add the printed tags. `notch.js` is a classic script: load it once, in the root layout, before app scripts.
In React, Next, Vue or Svelte, load it as a static script and call `window.StatusNotch.*` from client code only.

## 3. Theme
Edit `theme.css` using the site's own colors and font. Cover light and dark if the site has both, using its selector.
Keep text readable on the glass: check success, error and warning rows in each mode. Do not change sizes, radii or motion.

## 4. Move every message into the notch
Remove the old displayer completely: its calls, markup, styles, scripts and package dependency. Two message systems must not remain.

| Old | New |
|---|---|
| toast, snackbar, flash banner, `alert()` | `toast(text, "success" \| "error" \| "info")` |
| `new Notification(...)`, permission prompts | `toast(...)`; delete the permission request |
| spinner or "Saving..." text for a job | `await runTask("saving…", fn)` (a throw is logged as failed) |
| counted job | `runTask(label, async id => Activity.update(id, null, done, total))` |
| very frequent progress | `const p = liveProgress(key, "scanning"); p.set(done, total); p.stop()` |
| technical detail, `console.log` worth keeping | `dlog(text, level, ctx)`, `derr(what, error, ctx)` |

- Show a message after `runTask` for errors (`.catch(e => toast(e.message, "error"))`); the pulse bars only cover the running time.
- Form validation: put the message in the notch and keep the field highlighted with `aria-invalid`.
- `confirm()` and `prompt()` need an answer, which the notch does not collect. Keep them, and tell the user.
- Push notifications that arrive while the site is closed cannot appear in a page element. Don't remove them silently: ask.
- The log is saved in the visitor's browser and can be downloaded. Never pass passwords, tokens or personal data in `ctx`.

## 5. Keep the defaults
Starts **top middle**. Visitors can hold (~0.3s) and drag it to the corners, top/bottom center, side middles, or along a side edge; the spot is remembered.
"Auto position" returns it to top middle. Until a visitor places it, it moves aside if a button or link is under it, so on a site with a full header it may rest elsewhere. Check this and tell the user.

## 6. Verify, then report
- `python3 scripts/audit.py <source-dir>` shows `REPLACE: 0`; read the REVIEW list.
- In a browser at phone and desktop widths: rest circle top middle; message pill; job with pulse bars and progress; failed job shows as error; tap opens; swipe or stepper switches Activity/Debug; drag, reload, position kept; Esc and outside tap close.
- Report what was removed, what you kept (and why), and anything you could not test.

API details are in the header of `templates/notch.js`.

## Files

- `scripts/install.py`: copies the notch into a site and prints the tags to add
- `scripts/audit.py`: finds old toasts, alerts and notifications (REPLACE and REVIEW lists)
- `templates/notch.js`, `templates/notch.css`: the notch itself; do not edit
- `templates/theme.css`: per-site colors and font; the only file to edit
- `templates/demo.html`: the notch on its own
- `README.md`: human-facing overview
- `metadata.yaml`: name, version, category, description
