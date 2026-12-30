---
name: icon-creation
description: Create clean, soft, homogeneous SVG icon families in six weights (thin, light, regular, bold, fill, duotone) from a word, a sketch, an image or an existing SVG; builds whole families of "base + badge" variants (X-add, X-lock, X-search...) in one command, with checking, contact sheet and packaging included. New icons follow a gated workflow in which a concept image is generated from a fixed prompt, approved, converted to SVG, then used for the other weights. Use for any request for an icon, glyph, pictogram, symbol or icon set, for restyling an SVG into weights, or for new icons that must match existing ones, even if "SVG" is never said.
---

# Icon Creation

Everything needed is in this folder. **Do not write new tooling** (path helpers, rasterizers, contact sheets,
bounding-box checkers, zip scripts): `templates/icons.py` already has them. Spend the effort on the drawing.

## Workflow for a new icon (follow in order)

A **new icon** is a subject with no spec in `library/` or `examples/` and no SVG from the person. It goes through three
steps, so the person agrees on the drawing before any variant is built. Drawing straight to SVG skips that agreement.

**Step 1: concept image, then stop.** Read `references/image-prompt.md`, put the subject into the master prompt and
create the image with the image generation tool.
- No image tool here: give the person the filled-in prompt in a code block, ask them to run it in their image generator
  and upload the PNG/JPG. Do not substitute your own drawing and call it the concept image.
- A sketch or photo from the person is a reference for this step (pass it to the generator if it takes one).
- Check the result against section 8 of the prompt and regenerate obvious failures before showing it.
- Show it and ask: "Approve this design, or what should change?" **End the turn.** Only a clear yes moves on; a change
  request repeats step 1. Several new icons: show all the images together and collect approvals in one round.

**Step 2: convert the approved image to SVG.** Save the approved file and run the converter; do not redraw by eye.

    python3 templates/icons.py trace approved.png NAME work/     # -> work/NAME.json + work/NAME-trace.png
    python3 templates/icons.py build work/NAME.json out/         # out/NAME.svg is the regular (normal) variant

Open `NAME-trace.png` (red = traced centreline on the grey source) and compare `NAME.svg` with the approved image.
If a line is missing, doubled or bent, fix the paths in `NAME.json` (or `--threshold 160` for faint art) and rebuild.
The approved image decides shape and proportion; the grid rules below decide stroke, size and margins.

**Step 3: variants from that SVG.** `NAME.svg` is the normal variant and `NAME.json` the single source for thin, light,
bold, fill and duotone (`build` writes them all). Never generate a new image per weight. Check the fill and bold:
- a ring or other real hole that came out solid: add its closed path to `knock.holes`, and cut it from `tint`;
- a gap closed up in bold: add a `bold` override;
- arrows and chevrons: follow *Weight rules* (real triangles).
Base + badge families: run steps 1 and 2 for a new base only, then use `NAME.json` as the combo `base`.

**Skip to the build** when: the subject is in `library/`/`examples/`, the person supplies an SVG, the icon is lettering,
a badge glyph or an arrow built by `arrows.py`, or the person says to build without an image. The limits in *Logos,
emblems, people and characters* apply before step 1.

## Fast path

| The request is... | Do this |
|---|---|
| a single icon, name only | `library/{name}.json` exists? build it. Otherwise the three-step workflow above |
| a list of icons that are all **one subject + a modifier** (wifi-lock, wifi-add, bell-off, folder-search ...) | **combo**: one base spec + `combo.json` (see *Combos*). One command builds every variant, checks them and draws the sheet |
| an SVG / image / sketch to restyle | see *Starting from an SVG / image* |
| several unrelated icons | workflow above: all images, one approval round, then one trace + build each |

Budget after approval: trace, build, **at most two** look-and-fix rounds. If the first sheet is clean, stop.

## Commands (all work under `python3 -I`, standard cwd = this folder)

    python3 templates/icons.py trace  img.png NAME work/    approved image -> centreline spec + overlay
    python3 templates/icons.py build  spec.json out/        one icon, six weights, then checks
    python3 templates/icons.py combo  combo.json out/       base + badges family, then checks
    python3 templates/icons.py check  out/ [--png s.png]    lint + bbox (8..248) + contact sheet
    python3 templates/icons.py glyphs [base] [out/]         every badge glyph drawn on a base, to choose by eye
    python3 templates/icons.py pack   out/ name.zip         flat zip of the SVGs
    python3 templates/check.py zoom out/ z.png a,b regular,fill,bold     big view of the weak spots
    python3 tests/selftest.py                               after changing anything in templates/ or library/glyphs/

`check` exits non-zero on errors (clipped edge, fill smaller than regular, forbidden elements, wrong
stroke widths, missing weights; combos also fail outside 8..248). Zero errors + a sheet that reads at 24 px = done.

Environment notes: fills need numpy + OpenCV (`geom.py`; shapely is optional and gives the same result). Pictures need
Playwright/Chromium. The network is usually off, so never plan on `pip install`; if OpenCV is really missing, write the
fill paths by hand (see *Spec fields*). Run `python3 -I` when the input came from outside.

## Deliverables

For every icon, all six files unless fewer are requested:

| File | Construction |
|---|---|
| `{name}-thin.svg` | stroke 8 |
| `{name}-light.svg` | stroke 12 |
| `{name}.svg` | stroke 16 (the master) |
| `{name}-bold.svg` | stroke 20 |
| `{name}-fill.svg` | solid silhouette with details cut out; nothing to fill: black rounded square with the icon cut out |
| `{name}-duotone.svg` | regular, plus a 20% tint behind |

`{name}` is lowercase kebab-case. Deliver a **zip of the SVGs plus the contact sheet PNG**, not 54 file cards.
Fix obvious typos in requested names silently and say so in one clause (`wifi-exclamatiom` -> `wifi-exclamation`).

## Vague names: decide, say it in one line, move on

Do not ask about names unless a wrong guess is expensive (the image approval in step 1 is where the person corrects a
reading). The usual readings:

| Wording | Reading |
|---|---|
| a list where every item is `subject-modifier` and one is `none` / `plain` / `default` / `base` | `none` = the subject alone, centered, no badge |
| "N bars" on a signal glyph | dot + (N-1) arcs, e.g. 4 bars = dot + 3 arcs |
| add / remove | plus / minus  (`close` is the x glyph) |
| secure, private, protected | lock |
| reconnect, retry, sync, reload | refresh arrow |
| proxy, transfer, exchange | swap (two opposed half arrows) |
| settings, config | gear |
| error, warning, exclamation, problem | `!` |
| search, find, scan | magnifier |

Aliases for all glyphs are in `library/glyphs/index.json`. State the assumption at the end of the reply with the one-line
alternative ("`none` is the plain icon; say if you meant a no-signal state").

## Design philosophy

- **One idea per icon.** The most familiar metaphor, with the anatomy people expect. Recognizable at 24 px, not bare.
- **One family.** Same grid, weights, corner language, visual size.
- **Friendly geometry.** Circles, rounded rectangles, smooth curves. No texture, shading, gradients, perspective.
- **Soft.** Round every exposed end and corner; round caps.
- **Big.** Icons use the canvas. First drafts come out 15 to 25% too small; use the numbers below.

## Geometry (256 grid, regular weight)

- Canvas `0 0 256 256`, stroke 16, `round` caps and joins.
- **Centerline** stays inside 16 to 240. The **outer edge** is the centerline plus 8 (regular), plus 10 (bold) and should stay
  inside **8 to 248**, bold included (`check` warns; combos enforce it). Only tips that protrude (stem, fuse, ground
  line) may reach centerline 248; anything clipped by the canvas is an error.
- Optical size: circle and disc 208 across, centerline r 96; tall objects about 224 tall; wide objects up to 240 wide.
- Center by visual mass, not only by bounding box.
- Corner radius on the centerline: 8 small parts, 16 standard, 24 or more for large bodies. No sharp 90 degree corners.
- Angles of 45, 30 or 15 degrees where the subject allows. Snap anchors to multiples of 4, preferably 8.
- **Gaps are edge to edge.** Between separate stroked parts: clear gap >= 16 at regular and >= 12 at bold as a hard
  minimum; aim for 32 / 24, i.e. **center-to-center spacing 48** (concentric arcs, rings, bars). A dot of radius 12 (bold 14)
  next to a stroke needs center distance >= 52. Exploded pieces (donut sectors) are separated by a stroke, not empty space.
- Dot radius: thin 8, light 10, regular 12, bold 14. Weights grow about the centerline (edges +4, +6, +8, +10).
  Never rescale between weights; only the stroke changes.

## Weight rules

- **Fill, closed body** = regular outer edge, solid, details cut out. Build it with `knock`: `plate` = centerline silhouette, `grow` 8.
  Never shrink it. Cut: interior dots `cutDots` (r 12); enclosed features `holes`; interior lines `cuts` (8 to 12 wide);
  protruding strokes (stem, fuse, handle) stay solid via `add`.
- **Fill, nothing to fill** (signs, stroke figures, waves, fans, snowflakes, letters; **not** arrows or chevrons, see below): a solid rounded square (16..240,
  radius 52) with the icon cut out, so the background shows through. Glyph scaled to at most 0.72, cut 14 wide.
  **Never fill these by thickening strokes: fill must not read as a heavier bold.** Automatic when a spec has no `body`,
  `fill` or `knock.plate`; set `"fillStyle": "plate"` when it has a plate only for a small part (a head on a stick figure).
- **Arrows and chevrons: real triangles in fill and duotone, never a plate.** Close every chevron / arrowhead
  (apex plus two wing ends) into a triangle. Duotone: the closed outline, base edge included, with a 20% tint inside.
  Fill: the same triangle solid. Stems stop at the triangle base. Stacked chevrons get a 3.5 (24-grid) centreline gap
  so the triangles stay separate; a dot next to a base gets a shallower head. Thin to bold stay open strokes.
  `python3 templates/arrows.py source.svg|selection.html out/` does all of it (spec fields `heads`, `headLines`).
- **Duotone** = regular + 20% tint under the part that reads as the body. `tint` sets it.
- **Heavier sources:** to match a set whose regular is heavier than 16, set `strokeScale` (24-grid stroke 2 = 1.3333);
  all weights scale with it. `"caps": "butt"` matches sets with flat ends and sharp joins.
- **Bold** may simplify so holes stay open (`bold` overrides of `lines`, `dots`, `cutDots`, `body`); never shrink the icon.

## Combos: base + badge

A badge is a small glyph in a corner of a base icon (wifi + lock, folder + plus). One base spec, one `combo.json`:

    {"base": "bomb", "prefix": "bomb-", "plain": "plain",
     "badges": {"secure": "lock", "add": "add", "error": "exclamation"},
     "layout": {"corner": "br", "disc": 46}}

`base`: `library/NAME.json`, `examples/*/NAME.json` or a path. `badges`: a list of glyph names/aliases, a
`{suffix: glyph}` map, or `"all"`. `plain` also builds the base alone, centered. Layout keys (all optional): `corner`
(br, bl, tr, tl), `disc`, `scale` + `offset` (force placement), `clear`, `margin`, `mode` (`auto` | `fit` | `halo`), `halo`.

What `combo.py` does for you:
1. **Auto-fit**: the badge disc is anchored in its corner (outer edge at 248); the base is anchored in the opposite
   corner at the largest scale (1.00, 0.95 ... 0.50) that keeps the clearance to the disc at regular and bold. Only the
   geometry scales; stroke widths and dot radii never do. A base that leaves its badge corner free stays at 1.00.
2. **Halo fallback**: when the base fills that corner (house, barn, folder) it cannot fit; the base is then kept at full
   size and **cut away around the badge** (cut radius = disc + `halo`, default 8) in every weight, baked into
   traced filled shapes (so those outline weights are not editable strokes; the badge strokes still are).
3. Merges base + glyph into one spec (lines, dots, bold overrides, tint, fill) and writes all six weights.
4. Checks the fill gap base <-> badge (warns under 8), then `check` runs lint, bbox and the sheet.

**Badge glyphs** (`library/glyphs/`, drawn around (0,0), centerline extents <= 34 so bold stays inside 46):

| Kind | Glyphs | Fill |
|---|---|---|
| sign | add, remove, close, check, exclamation, info, refresh, swap, arrow-up/down/left/right | disc r 46 with the glyph cut out |
| object | settings (gear), lock, unlock, search | the object's own solid silhouette |

Choose by eye with `icons.py glyphs BASE`. To add a glyph, add it to `templates/make_glyphs.py`, run it, run `selftest.py`.

**What does not work at badge size (about 70 units across, stroke 16):** anything with two or more parallel strokes inside
a small box, text, a face, a question mark (hook + gap + dot needs ~90 high), a clock (hands collide with the ring at
bold), full-size `<->` arrows, toothed gears with more than 6 teeth. Simplify (harpoons instead of arrows, stubs instead of
teeth) or use a bigger disc; do not shrink strokes.

**Authoring a base for combos:** any normal spec works. Keep stroke widths standard; give it `tint` and either `knock` or a
hand-made `fill`; prefer a base whose corner opposite the badge is solid and whose badge corner is empty (a fan, a bell,
a bomb fit at full size; solid boxes get the halo). `knock` blocks are transformed with the base so fills stay exact.

## Spec fields

- `body`: closed centerline paths (stroked; tinted in duotone unless `tint`). May be `""`.
- `lines`: interior or attached strokes. `dots`: solid dots (outline and fill). `cutDots`: dots in outline, holes in fill (`cutR`).
- `fillDots`: dots drawn in fill (`[]` when the fill path already contains them). `tint`: duotone background path.
- `knock`: builds `fill`: `plate`, `grow`, `close`, `closeAfter`, `holes`, `cuts`, `cutWidth`, `cutScale`, `cutDy`, `add`, `addWidth`.
  Computed with shapely if installed, else OpenCV (`geom.py`) with the same semantics (cut widths scale with `cutScale`).
- `fill`: explicit fill path (evenodd), written by `knock` or by hand. `fillLines`, `fillWidth`, `edge`: hand-built fills.
- `solid`: `{thin, light, regular, bold: path}` extra filled shapes in the outline weights (used by halo combos).
- `bold`: overrides of `lines`, `dots`, `cutDots`, `body`. `grid`: source grid (default 256).
- Paths may use any SVG command (M L H V C S Q T A Z, absolute or relative) in `knock`, `combo`, `geom`; arc flags need spaces.

## Workflow

1. **Read the input**, apply *Vague names*, pick the fast-path row.
2. **Get the spec**: new icon = steps 1 and 2 above; known subject = from `library/` or `examples/`; combo = `combo.json`.
3. **Build** with `icons.py` (the checks run themselves).
4. **Look** at the sheet at 24 px and 96 px; `check.py zoom` the weakest two. Fix the spec, never the output files.
5. **Pack** and deliver: zip + sheet, a one-line assumptions note, nothing else.

## Quality check (what `check` cannot see)

- All six weights read as the same object at the same size; holes and gaps stay open in bold.
- Recognizable at 24 px. No accidental tangents or hairline slivers (look for near-touching caps).
- Fill is a deliberate solid drawing with details cut out, not a thickened outline.
- Badge sits clear of the base in every weight; glyph readable in bold and fill.
- A reference set overlay: at least 90% pixel overlap at regular weight.

## Starting from an SVG

The source is the truth for shape and proportion.
1. Read its `viewBox`, and whether it is stroked (centerlines) or filled (outlines).
2. **Stroked:** copy path data into the spec, set `grid`, recompute onto 256 for an offset viewBox. A 24-grid stroke-2 icon
   is heavier than 16 on 256 (21): keep it with `strokeScale` if matching that set, else redraw at 16.
3. **Filled outline:** trace the centerline midway between inner and outer contours, then rebuild. Never stroke an outline.
4. Overlay old and new at regular weight and correct drift. Change only what was asked; report what you altered.
**Mixed sources** (24-grid beside 256-grid, a `0 -960 960 960` Material export): point it out and redraw outliers.
If the source carries a license notice, keep it in a `LICENSE`/`NOTICE` file beside the output.

## Starting from an image

- **Approved concept image (step 1):** trace it with `icons.py trace`, as in the workflow.
- **The person's sketch or photo:** a clue only. Use it as the reference for step 1; do not trace it.
- **Their own finished black-on-white line art** that they want as the icon: it already counts as approved, so start at step 2.

The converter needs black outlines of even thickness on white. It is not for shading, colour or large solid areas.

## Logos, emblems, people and characters

**Logos and government emblems** belong to their organizations; redrawing transfers no rights. Point to the official brand
kit; restyle only if it is the person's own, they have permission, or a verified license allows it (record owner, source,
license in `NOTICE`); never claim a mark is open source unless verified; otherwise offer a generic icon.
**Film, TV, game and book characters, and actors in role:** do not draw them; offer an original archetype.
**The person's own likeness, pet or artwork:** fine; simplify to a few friendly shapes.

## Text in icons

**All lettering is set in the `classy` font. Never draw text in any other font** (the old `dexy` is retired). Prefer drawn
paths when the letters are a simple shape; use live text whenever an icon needs words, digits, units or a sub/superscript
(`10mp`, `x2`, `H2O`). Live `<text font-family="classy">`, no `font-weight`; bold only:
`stroke="currentColor" stroke-width="8" stroke-linejoin="round" paint-order="stroke"`.

The `@font-face` lives in the page, never in the SVG (the generated `preview.html` already has it):

    @font-face {
      font-family: 'classy';
      src: url('https://vkfonts.storage.googleapis.com/classy.woff2') format('woff2');
      font-weight: normal;
      font-style: normal;
    }

- **Place it by ink, not by the line box.** Use `text-anchor="middle"` and an explicit baseline `y` worked out from the glyph
  extents, so the letters (not the font's ascent/descent) are centered. For one short line `x="128" y="128"` with
  `dominant-baseline="central"` is acceptable. Fit the lettering inside 16..240 (bold included).
- **Several lines** (`10` over `mp`): one `<text>` per line, same `font-size`, baselines one line pitch apart (about 1.0 x size).
- **Sub / superscript:** a second `<text>` at about 55% of the main size, centered on a corner or edge point of the 256 square
  (top right = superscript, bottom right = subscript). Cut the main text away around it (mask rectangle, gap about 6% of the
  canvas) so the two never touch.
- **Weights:** classy has one weight, so thin, light and regular are the same plain text; bold adds the stroke above; **fill** is a
  disc or rounded square (circle r 112, or 224 rounded square, outer edge inside 8..248) with the text knocked out via `<mask>`;
  duotone is regular with a 20% tint shape behind. Do not fake thin/light by shrinking the glyphs.
- **Masks:** put `<mask>` directly under `<svg>` (never inside `<defs>`) and give it an `id` unique to that file, for example
  `{name}-cut`, so several inline icons on one page cannot share a mask. Mask content may use `#fff` / `#000` only.
- Tell the person that an SVG shown as `<img>` cannot load web fonts: text icons need inline SVG or the Delluna renderer.
- The Delluna **Text icon maker** (Studio and Admin) builds exactly this, and Admin can register the result.

## Clean output

Only the `<svg>` root and drawing elements: no comments, title, desc, metadata, editor tags, ids (the one exception: the `id` of a `<mask>`), classes, inline styles,
data attributes, raster images, filters, gradients, scripts. Color is always `currentColor`. Licenses go in a separate
file. `check lint` enforces this.

## Files

- `templates/icons.py`: the one entry point (build, combo, check, glyphs, pack); `combo.py`, `geom.py`, `check.py`, `make.py`, `build_icons.py`, `knockout.py` and `make_glyphs.py` sit beside it
- `templates/img2svg.py`: approved image -> centreline spec (`icons.py trace`)
- `references/image-prompt.md`: the master prompt for step 1
- `templates/arrows.py`: arrows and chevrons from 24-grid stroke artwork
- `templates/spec.json`: starting spec for a new icon
- `references/canon.md`: how each known subject is constructed, combo conventions, dead ends
- `library/`: tuned base specs; `library/glyphs/` holds the badge glyphs and `index.json` (aliases)
- `examples/wifi/`: a complete combo (base generator and `combo.json`)
- `tests/selftest.py`: run after changing anything in `templates/` or `library/glyphs/`
- `README.md`: human-facing overview
- `metadata.yaml`: name, version, category, description
