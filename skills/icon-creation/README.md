# icon-creation

A skill that turns a name, word, sketch, image or SVG into a matching icon family: thin, light, regular, bold, fill and duotone.

## Contents

| Path | Purpose |
|---|---|
| `SKILL.md` | Design rules and workflow |
| `references/canon.md` | How each known subject is constructed, and conventions for new ones |
| `library/*.json` | Tuned specs: acorn, alien, baseball-helmet, bomb, barn, chart-donut, currency-inr, cookie, cross, keyhole |
| `templates/make.py` | One command: spec to six SVGs and a preview |
| `templates/build_icons.py` | Builder (standard library only) |
| `templates/knockout.py` | Optional: computes fills as silhouette minus details (needs shapely, svgelements) |
| `templates/spec.json` | Starting spec (alien) |
| `templates/example/` | Output of the starting spec |

## Use

    python templates/make.py library/bomb.json out/

Or ask: "Make a lantern icon in all styles", "Here is my SVG, extend it into the full set", "Draw an icon from this sketch".

## Good to know

- Icons are paths. When an icon needs lettering, it uses `<text font-family="dexy">`, with the dexy `@font-face` supplied by the page, never another font (see *Text in icons* in `SKILL.md`).
- Outline weights are live strokes (editable). For tools that need filled outlines, use "outline stroke" on a copy.
- Fill is the regular outer edge with details cut out; duotone tints the part that reads as the body.
- Company logos and government emblems remain their owners' property. Film and book characters are not drawn; original alternatives are offered.
- Set your own licence for the icons you create before publishing them.
