---
name: icon-creation
description: Create clean, soft, homogeneous SVG icon families in six weights (thin, light, regular, bold, fill, duotone) from a word, a sketch, a reference image or an existing SVG. Use this whenever someone asks for an icon, glyph, pictogram, symbol or icon set, wants an SVG restyled or extended into weights, or wants new icons to match ones they already have, even if they don't say "SVG". Works from a name alone.
---

# Icon creation

## Deliverables

For every icon, produce all six files unless the person asks for fewer:

| File | Construction |
|---|---|
| `{name}-thin.svg` | stroke 8 |
| `{name}-light.svg` | stroke 12 |
| `{name}.svg` | stroke 16 (the master) |
| `{name}-bold.svg` | stroke 24 |
| `{name}-fill.svg` | solid silhouette (= outer edge of regular) with details cut out |
| `{name}-duotone.svg` | regular, plus a 20% tint behind |

`{name}` is lowercase kebab-case (`alien`, `currency-inr`).

## Start here when only a name is given

1. Check `library/{name}.json`. If it exists, build from it (step 3 below) and stop.
2. Otherwise read `references/canon.md`: the subject's anatomy, the proportions and the conventions of this family. Find the closest library icon and borrow its construction (a new tool follows the bomb, a new building follows the barn, a new sign follows the keyhole or currency icon).
3. Build: `python templates/make.py spec.json out/` (standard library only; `knock` also needs `pip install shapely svgelements`).

## Design philosophy

- **One idea per icon.** Use the most familiar metaphor, drawn with the anatomy people expect (a bomb has a neck, a fuse and a highlight; a barn has a gambrel roof, hatch, ground line and X door). Recognisable at 24 px, but not bare.
- **One family.** Every icon shares grid, weights, corner language and visual size.
- **Friendly geometry.** Circles, rounded rectangles and smooth curves. Calm: no texture, shading, gradients or perspective.
- **Soft, not blobby.** Round every exposed end and corner. Stroke ends are round caps; keep the object's character.
- **Big.** Icons use the canvas. Blind drafts of this skill came out 15 to 25% too small; the numbers below are the fix.

## Geometry (256 grid, regular weight)

- Canvas `0 0 256 256`, stroke 16, `round` caps and joins.
- **Centreline** stays inside 16 to 240. The **outer edge** is the centreline plus 8, so it spans 8 to 248. Tips that protrude (a bill, a fuse end, a ground line) may reach centreline 248, so the edge touches 256.
- Optical size: circle and disc 208 across (outer edge 24 to 232), centreline r 96; tall objects about 224 tall; wide objects up to 240 wide.
- Centre by visual mass, not only by bounding box.
- Corner radius on the centreline: 8 small parts, 16 standard, 24 or more for large bodies; outer corners of a cross or plus are 8. No sharp 90° corners.
- Angles of 45°, 30° or 15° where the subject allows.
- Gap between separate parts: at least 16 on the centreline at regular (bold needs 24 or more). Pieces of an exploded shape (donut sectors) are separated by a stroke, not by empty space.
- Snap anchors to multiples of 4, preferably 8.
- Dot radius: thin 8, light 10, regular 12, bold 16.
- Weights grow evenly about the centreline, so thin, light, regular, bold have outer edges at centreline +4, +6, +8, +12. Never rescale between weights; only the stroke changes.

## Weight rules

- **Fill** is the regular outer edge, solid. Build it with `knock`: `plate` = the centreline silhouette, `"grow": 8`. Never shrink or "slim" it (that was the old rule and it made every fill 10% too small). Then cut the details:
  - interior dots (cookie chips): `cutDots` (hole radius 12);
  - enclosed features (eyes, windows, ear hole): `holes`, drawn at roughly the outer size of the feature;
  - interior lines (mouth, highlight, flap seam): `cuts`, 8 to 12 wide;
  - protruding strokes (stem, fuse, bill, eaves, ground line) stay solid: `add`.
- **Glyphs and signs without a body** (currency, letters, a keyhole, a check, a warning mark): fill is a **disc** (outer r 104) with the glyph knocked out. Glyphs sit at about 0.7 scale and 11 wide in the disc (`cutScale 0.7`, `cutWidth 16`, `cutDy 8`). Abstract signs such as the keyhole are drawn in a ring (centreline r 96) in the outline weights, so they match the disc in fill.
- **Duotone** is regular plus a 20% tint under it. The tint is the whole silhouette by default. For multi-part objects tint the part that reads as the body or content: the acorn nut (not the cap), the keyhole opening (not the ring), the right half of a donut, a barn's door panels, the ₹ bowl block. Set it with `tint`.
- **Bold** may simplify so holes stay open: drop the X in the barn door, shrink the alien eyes into almonds. Use `bold` overrides; never shrink the icon.

## Spec fields

- `body`: closed centreline paths. Stroked in outline weights; tint in duotone unless `tint` is given. May be `""` when everything is in `lines`.
- `lines`: interior or attached strokes (stems, fuses, spokes, doors).
- `dots`: `[[cx, cy], ...]` solid dots in outline, repeated in fill.
- `cutDots`: dots in outline weights, cut out as holes (radius `cutR`, default 12) in fill. Interior details.
- `fillDots`: override which dots appear in fill (use `[]` when none).
- `tint`: duotone background path.
- `knock`: builds `fill` (see `templates/knockout.py`): `plate`, `grow`, `close`, `holes`, `cuts`, `cutWidth`, `cutScale`, `cutDy`, `add`, `addWidth`.
- `fill`: the explicit fill path (`evenodd`), written by `knock` or by hand. Old `slim` and `hole` still build but are not recommended.
- `fillLines`, `fillWidth`, `edge`: hand-built fills only.
- `bold`: optional overrides of `lines`, `dots`, `cutDots`, `body`.
- `grid`: size of a square source grid (default 256).

## Workflow

1. **Read the input.** State any assumption in one line.
2. **Write one spec** per icon, following `templates/spec.json` (or the nearest `library/` entry).
3. **Build:** `python templates/make.py spec.json out/`
4. **Look** at `out/preview.html` at 24 px and 96 px, then overlay against any reference at regular weight. Fix the spec, not the output files.
5. **Deliver** the SVGs.

If code cannot run, write the six files by hand using the same numbers.

## Starting from an SVG

The source is the truth for shape and proportion.

1. Read its `viewBox`, and whether it is stroked (centrelines) or filled (outlines).
2. **Stroked:** copy the path data into the spec and set `grid`. For a non-square or offset viewBox, recompute coordinates onto 256 first. A 24-grid source drawn at stroke 2 is heavier than stroke 16 on 256 (2 × 10.67 = 21); redraw it at stroke 16.
3. **Filled outline:** trace the centreline midway between the inner and outer contours, then rebuild. Do not add a stroke on top of an outline, because the weight doubles.
4. Overlay old and new at regular weight and correct any drift.
5. Change only what the person asked for. Report anything you had to alter.

**Mixed sources.** If a set mixes grids, cap styles or stroke ratios (a 24-grid stroke-2 icon beside 256-grid outlines, or a fill from a `0 -960 960 960` Material export), point it out and redraw the outliers to these rules.

If the source carries a licence or copyright notice, keep that notice in a `LICENSE` or `NOTICE` file beside the output.

## Starting from an image

Treat it as a clue. Identify the subject and its two or three defining features, then draw it fresh on the grid. Don't auto-trace.

## Logos, emblems, people and characters

**Logos and government emblems.** These belong to their organisations. Being publicly visible does not make them open source, and redrawing one transfers no rights.
- Point the person to the official brand kit or emblem usage rules.
- Restyle a mark only if it is the person's own, they have permission, or you have verified a licence that allows modification. Record owner, source and licence in a `NOTICE` file.
- Never state that a mark is open source unless verified.
- Otherwise, offer a generic icon (building, shield, bank, chat bubble).

**Film, TV, game and book characters, and actors in role.** Do not draw them, including for personal use. Offer an original archetype (a pirate with a tricorn, a young wizard with a star wand) that carries none of the character's or actor's signature features.

**The person's own likeness, pet or artwork.** Fine. Simplify to a few friendly shapes.

## Text in icons

Prefer drawn paths. Only when an icon genuinely needs lettering (a word, initials, a numeral, a code such as "PDF" or "A+") use a live `<text>` element, and **always set the font family to `dexy`**:

```html
<text font-family="dexy" ...>PDF</text>
```

The font is loaded with this exact rule. It never goes inside the SVG; put it in the page or stylesheet that displays the icons (the generated `preview.html` already has it):

```css
@font-face {
  font-family: 'dexy';
  src: url('https://vkfonts.storage.googleapis.com/dexy.woff2') format('woff2');
  font-weight: normal;
  font-style: normal;
}
```

- Never substitute another font, and never fall back to `sans-serif`, `Arial` or `system-ui` in icon text. `font-family="dexy"` only.
- Dexy has one weight (`normal`). Do not set `font-weight`. Weights thin to bold keep the same text at the same size; for bold only, add `stroke="currentColor" stroke-width="8" stroke-linejoin="round" paint-order="stroke"` to thicken it.
- Fill: the disc with the text knocked out, done with a `<mask>` (white disc, black `<text>`), since `knock` cannot cut live text. Duotone: regular plus the 20% tint behind.
- Centre with `text-anchor="middle"` and `dominant-baseline="central"` at `x="128" y="128"`. Keep the text inside the 16 to 240 centreline box.
- Tell the person that SVGs displayed as `<img>` cannot load web fonts; for portable files, inline the SVG in the page, or convert the text to outlines on a copy.

## Clean output

Each SVG holds only the `<svg>` root and drawing elements.

- No comments, `<title>`, `<desc>`, `<metadata>`, `<marker>`, editor tags, `data-*` attributes, ids, classes or inline styles.
- No raster images, filters, gradients or scripts. No text or fonts either, except lettering that the icon needs, which uses `<text font-family="dexy">` as in *Text in icons* (the `@font-face` stays outside the SVG).
- Colour is always `currentColor`.
- Licence information goes in a separate file, never inside the SVG.

## Quality check

- All six weights read as the same object, and the same size: fill and duotone share the regular bounding box.
- Recognisable at 24 px; holes and gaps stay open in bold.
- Visual size and centring match the rest of the set (outer edge 8 to 248 at most).
- No accidental tangents, hairline slivers or near-misses.
- Fill is a deliberate solid drawing with details cut out, not a thickened outline.
- When a reference set exists, overlay it: aim for at least 90% pixel overlap at regular weight.
