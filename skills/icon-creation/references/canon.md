# Canon: how each subject is drawn in this family

All coordinates are on the 256 grid, centreline, regular weight (stroke 16). Complete specs are in `library/`. When a requested name is not here, find the nearest relative and copy its construction.

## Conventions seen across the family

- Objects face **right** when they have a front (helmet bill, fuse).
- Wide symmetric objects are centred on x = 128. Round objects have centreline r 96 (outer edge 104).
- Small attached strokes (stem, fuse, bill) are lines, not shapes. They run into the body.
- Windows, eyes and highlights are small and few: one hatch, two eyes, one highlight arc.
- Any detail the object really has but that is not needed at 24 px is left out (barn planks, bomb rim lines, acorn scales).

## Subjects

| Name | Construction |
|---|---|
| `acorn` | Cap: flat-bottomed dome, x 32 to 224, y 56 to 112, corner radius 48, the bottom edge is the bar. Nut: walls x 40 / 216 from y 112, bells in, then tapers with a slight concave to a tip at (128, 232). Stem: from the cap top at (128, 56) up, arcing right, end (160, 16). Tint: nut only. Fill: cap and nut are separated by a cut at y 124. |
| `alien` | Egg head: r 88 top at y 24, widest at y 112, chin at (128, 232), x 40 to 216. Eyes: two lens shapes (two arcs r 32) slanted so the points face the temples, left tips (72, 104) and (112, 144), mirrored on the right. Mouth: short line (112, 184) to (144, 184). No antenna. Bold: eyes shrink to almonds (r 28 at 80,112 to 104,136) so they stay solid. |
| `baseball-helmet` | Faces right. Dome: semicircle r 96, centre (120, 128), left edge x 24. Body drops to y 216 with r 64 corners, right wall x 192. Bill: line from (216, 128) to (240, 128). Ear flap: seam from (152, 128) down, curving to (122, 205). Ear hole: ring r 20 at (88, 156). Fill: ear hole r 13 cut, flap seam cut. |
| `bomb` | Round body r 80, centre (112, 160), with a rounded neck (x 80 to 144, top y 64, corner 8) that breaks the circle. Fuse: S curve from the neck top, up over (144, 24), down through (216, 80), up to a round end at (248, 40). Highlight: arc r 40 from (64, 168) to (104, 208). Fill: fuse solid, highlight cut. |
| `barn` | Gambrel roof: (16, 124), (56, 72), (128, 24), (200, 72), (240, 124). Walls at x 32 and 224 from y 104 to the ground. Ground line y 200 from x 16 to 240. Door x 72 to 184, y 120 to 200, with an X. Loft hatch: short line (112, 88) to (144, 88). Bold: drop the second diagonal. Fill: four triangle panels and the hatch are cut; eaves and ground stay solid. Tint: the four door panels. |
| `chart-donut` | Centre (128, 128). Outer r 96, hub r 40. A 60° wedge is missing between 90° and 150° (up to up-left). Spokes: vertical at x 128 (top and bottom), 150° edge, and a spoke at 190° (about 10° below west). Pieces: right half, a small upper-left, and a lower-left. Tint: right half. Fill: disc r 104, hub hole r 32, wedge and spokes cut 10 wide. |
| `currency-inr` | Bars at y 40 and y 80, x 72 to 200. Bowl: semicircle r 52 centre (108, 92) from (108, 40) to (108, 144). Leg: (72, 144) to (160, 224). Strokes only. Fill: disc with the glyph cut (see Weight rules). Tint: the block (72, 40) to the bowl. |
| `cookie` | Circle r 96, centre (128, 128), with two scalloped bites r 48 from (128, 32) to (176, 80) to (224, 128) in the upper right. Chips: four dots at (84, 108), (132, 124), (92, 164), (156, 172). Fill: chips cut (r 12). |
| `cross` | Latin cross: vertical x 104 to 152, y 24 to 232; arms x 48 to 208, y 80 to 128. Corner radius 8, including the inner corners in fill. |
| `keyhole` | Ring r 96 at (128, 128). Keyhole: circle r 32 at (128, 112) merged into a foot, base (101, 176) to (155, 176). Tint: the keyhole only. Fill: disc r 104 with the keyhole cut (r 28, base y 172). |

## Naming a new icon

1. Pick the one object that most people picture for the word.
2. List its two to four defining parts (the acorn: cap, nut, stem).
3. Size it to the optical sizes in SKILL.md, then add parts from the largest to the smallest.
4. Decide fill (what is cut, what stays solid) and tint (the part that reads as the body) before building.
5. Overlay at 24 px in all six weights.
