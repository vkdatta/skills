# Icon Creation

Turns a name, word, sketch, image or SVG into a matching icon family (thin, light, regular, bold, fill, duotone), and builds
whole families of "base + badge" variants in one command, then checks them, draws the contact sheet and packs the zip.

## New icon workflow

1. A concept image is generated from the master prompt and you approve it.
2. The approved image is converted to SVG (the regular weight).
3. The other five weights are built from that SVG.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | The instructions: fast path, rules, combos, what fails |
| `references/canon.md` | How each known subject is constructed; open-stroke fills; combo conventions; glyph table; dead ends |
| `references/image-prompt.md` | Master prompt for the concept image |
| `templates/img2svg.py` | Approved image -> centreline spec |
| `library/*.json` | Tuned base specs: acorn, alien, baseball-helmet, bomb, barn, chart-donut, currency-inr, cookie, cross, keyhole |
| `library/glyphs/` | 16 tested badge glyphs + `index.json` (aliases: reconnect -> refresh, secure -> lock ...) |
| `examples/wifi/` | A complete combo: base generator, `combo.json` for 9 icons (benchmark: one command, about 15 s incl. checks) |
| `templates/icons.py` | The one entry point: build, combo, check, glyphs, pack |
| `templates/combo.py` | Base + badges: auto-fit, halo fallback, merged six-weight output |
| `templates/geom.py` | SVG path parser/transformer + OpenCV boolean ops (the shapely-free `knock`) |
| `templates/check.py` | lint, bbox (8..248), contact sheet, zoom, pack |
| `templates/make.py`, `build_icons.py`, `knockout.py` | Single-spec builder; knockout is the optional shapely variant |
| `templates/make_glyphs.py` | Regenerates `library/glyphs/` |
| `tests/selftest.py` | Run after changing tools or glyphs (about 30 s) |

## Use

    python3 templates/icons.py trace approved.png lantern work/
    python3 templates/icons.py combo examples/wifi/combo.json out/
    python3 templates/icons.py build library/bomb.json out/
    python3 templates/icons.py glyphs barn          # see every badge on a base
    python3 templates/icons.py pack out/ icons.zip

Or ask: "Make a lantern icon in all styles", "bell with add / remove / lock / search variants", "Here is my SVG, extend it
into the full set".

## Requirements

Python 3.8+, numpy, opencv-python(-headless). Optional: shapely + svgelements (same fills), Playwright (pictures and the bbox check).

## Good to know

- Outline weights are live strokes; halo-mode combos bake the base into filled shapes around the badge.
- Any lettering in an icon is live `classy` text (see *Text in icons* in `SKILL.md`); SVGs used as `<img>` cannot load the font.
- Company logos and government emblems stay their owners' property; film and book characters are not drawn.
- Set your own license for the icons you create before publishing them.
