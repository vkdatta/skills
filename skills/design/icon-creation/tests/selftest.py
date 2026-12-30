"""Self-test of the toolkit.   python3 tests/selftest.py     (about a minute)

1. geom round trips            2. raster knock == shapely-era fills in library/ (IoU >= 0.99)
3. glyph library limits        4. a full combo build (examples/wifi) passes lint + bbox
5. image -> spec -> six weights
Run it after changing anything in templates/ or library/glyphs/.
"""
import json, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "templates"))
import numpy as np
import geom

fails = []


def ok(cond, msg):
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond: fails.append(msg)


# 1
segs = geom.parse("m10 10 l40 0 a20 20 0 0 1 20 20 v30 h-60 z")
ok(geom.to_d(segs).count("A") == 1 and segs[-1] == ("Z",), "path parser: relative commands, arc, close")
x0, y0, x1, y1 = geom.bbox(geom.parse("M0 0A50 50 0 0 1 100 0"))
ok(abs((x1 - x0) - 100) < 0.5 and abs((y1 - y0) - 50) < 0.5, "arc bbox (semicircle 100 x 50)")

# 2
R = geom.fine()
for fn in sorted((ROOT / "library").glob("*.json")):
    sp = json.loads(fn.read_text())
    if "knock" not in sp or "fill" not in sp: continue
    m = geom.knock(sp["knock"], R)
    ref = R.blank()
    for pts, _ in geom.flatten(geom.parse(sp["fill"])):
        ref ^= R.polys([("M", *pts[0])] + [("L", *p) for p in pts[1:]] + [("Z",)])
    iou = (m & ref).sum() / (m | ref).sum()
    ok(iou > 0.99, f"knock {fn.stem}: IoU {iou:.4f}")

# 3
R4 = geom.Raster(4)
idx = json.loads((ROOT / "library/glyphs/index.json").read_text())
for name in idx["glyphs"]:
    g = json.loads((ROOT / f"library/glyphs/{name}.json").read_text())
    box = rad = 0
    for bold in (False, True):
        d = {**g, **g.get("bold", {})} if bold else g
        m = R4.strokes(geom.xf(geom.parse(d["lines"]), 1, 128, 128), 24 if bold else 16)
        for x, y in d.get("dots", []):
            m |= R4.disc(128 + x, 128 + y, 16 if bold else 12)
        ys, xs = np.where(m)
        if bold:
            box = max(np.abs(xs / 4 - 128).max(), np.abs(ys / 4 - 128).max())     # must stay inside +-46 at bold
        else:
            rad = float(np.hypot(xs / 4 - 128, ys / 4 - 128).max())              # sign glyphs must sit in the fill disc
    ok(box <= 46.5, f"glyph {name}: bold box half-size {box:.1f} <= 46")
    if g["kind"] == "sign":
        ok(rad <= 46.5, f"glyph {name}: regular radius {rad:.1f} <= 46 (inside the fill disc)")
bad = [a for a, t in idx["aliases"].items() if t not in idx["glyphs"]]
ok(not bad, f"every alias points at a glyph {bad if bad else ''}")

# 4
with tempfile.TemporaryDirectory() as t:
    r = subprocess.run([sys.executable, "-I", str(ROOT / "templates/icons.py"), "combo",
                        str(ROOT / "examples/wifi/combo.json"), t], capture_output=True, text=True)
    ok(r.returncode == 0 and " 0 errors" in r.stdout, "examples/wifi combo: 9 icons, lint + bbox clean")
    if r.returncode: print(r.stdout[-800:], r.stderr[-800:])

# 5
import cv2, img2svg
with tempfile.TemporaryDirectory() as t:
    im = np.full((1024, 1024), 255, np.uint8)
    cv2.circle(im, (512, 560), 320, 0, 36, cv2.LINE_AA)
    cv2.line(im, (512, 240), (600, 110), 0, 36, cv2.LINE_AA)
    cv2.circle(im, (512, 560), 40, 0, -1, cv2.LINE_AA)
    cv2.imwrite(f"{t}/a.png", im)
    spec = img2svg.trace(f"{t}/a.png", "a", t)
    ok("knock" in spec and len(spec.get("cutDots", [])) == 1, "img2svg: body and dot found")
    r = subprocess.run([sys.executable, "-I", str(ROOT / "templates/icons.py"), "build", f"{t}/a.json", f"{t}/out"],
                       capture_output=True, text=True)
    ok(r.returncode == 0 and " 0 errors" in r.stdout, "img2svg: traced spec builds six clean weights")

print("\nALL PASS" if not fails else f"\n{len(fails)} FAILED")
sys.exit(1 if fails else 0)
