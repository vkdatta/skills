---
name: split-slider
description: Add the Delluna-style split-track slider with a bar handle to any website or web app. Use when the user wants "the same sliders", this slider look, a custom range input with a label and live value, or to port the badge-maker sliders into another site (plain HTML, React, Vue, Svelte). Drop-in vanilla JS and CSS, no dependencies.
---

# Split Slider

A range slider with two bars that meet at a thin handle: filled bar (left, `--ink`), track (right, `--line`), a 4px vertical handle between them, and a label with a live value above. It is the slider in Delluna's badge maker.

## Steps
1. Install: `bash scripts/install.sh <site-assets-dir> --html <page.html>` (or copy the two template files by hand and add `<link>` + `<script>`).
2. Place sliders. Declarative:
   ```html
   <div data-split-slider data-label="Size" data-min="10" data-max="100"
        data-step="1" data-value="50" data-unit="%"></div>
   ```
   Read with `el.value`, set with `el.value = 70`, listen with `el.addEventListener("input", e => e.detail.value)`.
3. Or with state in your own code:
   ```js
   const s = SplitSlider.create(host, {
     label: "Size", min: 10, max: 100, step: 1,
     get: () => state.size, set: v => { state.size = v; render(); s.paint(); },
     format: v => v + "%"
   });
   ```
   `label`, `min`, `max`, `format` may be functions (dynamic ranges). Call `s.paint()` when state changes elsewhere.
4. Theme: set `--ink`, `--line`, `--muted` on `:root` (they are read with fallbacks), or override `--ss-ink`, `--ss-line`, `--ss-muted`, `--ss-focus`, `--ss-h`, `--ss-gap`, `--ss-bar` on a parent.

## Do not change (this is what makes it "exact")
- Left bar radius `12px 4px 4px 12px`, right bar `4px 12px 12px 4px`, 6px inset top and bottom, 6px gap each side of the handle, 40px hit area.
- `touch-action: pan-y` so the page still scrolls vertically on touch.
- Pointer capture for dragging; arrow keys step, Home/End jump.

## Frameworks
Call `SplitSlider.create` in an effect/mounted hook on a ref, and call `paint()` when props change. Keep the CSS global.

## Check
Open `templates/demo.html`: drag, use arrow keys, and confirm the value text and the box update.

## Files

- `templates/split-slider.css`: styles, themed through CSS variables
- `templates/split-slider.js`: `SplitSlider.create()` and declarative auto-init
- `templates/demo.html`: working example, open it to check the look
- `scripts/install.sh`: copies the two assets into a site and can add the tags
- `README.md`: human-facing overview
- `metadata.yaml`: name, version, category, description
