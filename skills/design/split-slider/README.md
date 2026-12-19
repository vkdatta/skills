# Split Slider

The slider from Delluna's badge maker, packaged as a reusable, dependency-free skill.

## Use

```bash
bash scripts/install.sh ./public/assets --html ./public/index.html
```

Then:

```html
<div data-split-slider data-label="Size" data-min="10" data-max="100" data-value="50" data-unit="%"></div>
```

## Contents

```text
split-slider/
├── scripts/install.sh        copy assets into a site (+ optional tag injection)
├── templates/
│   ├── split-slider.css
│   ├── split-slider.js
│   └── demo.html
├── README.md
├── SKILL.md                  instructions for the agent
└── metadata.yaml
```

## Theming

Uses your `--ink`, `--line`, `--muted` if present, else `#17181a`, `#e1e3e7`, `#777c84`.

## Origin

Ported from `shared/controls.js` and `shared/controls.css` (Delluna). Differences: prefixed `ss-` classes, no dependency on Delluna's variables, decimal-safe stepping (e.g. 0.5), Home/End keys, declarative `data-` mode.
