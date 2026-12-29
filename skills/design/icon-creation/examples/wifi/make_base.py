"""Writes examples/wifi/wifi.json: a procedurally drawn base (dot + 3 arcs) for the combo demo.
Shows how to author a base whose fill is hand-built (open arcs have no body to knock out):
fill = solid round-capped bands whose outer edges equal the regular outer edges, plus the dot."""
import json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "templates"))
from geom import f, P

cx, cy, RADII, HALF, T = 128, 198, [48, 96, 144], 45, 30
lines = ""
for r in RADII:
    x0, y0 = P(cx, cy, r, -HALF); x1, y1 = P(cx, cy, r, HALF)
    lines += f"M{f(x0)} {f(y0)}A{r} {r} 0 0 1 {f(x1)} {f(y1)}"
x0, y0 = P(cx, cy, RADII[-1], -HALF); x1, y1 = P(cx, cy, RADII[-1], HALF)
tint = f"M{cx} {cy}L{f(x0)} {f(y0)}A{RADII[-1]} {RADII[-1]} 0 0 1 {f(x1)} {f(y1)}Z"
h, fill = T / 2, ""
for r in RADII:
    rho = r + 8 - h
    a = math.degrees(math.asin((r * math.sin(math.radians(HALF)) + 8 - h) / rho))   # ends match regular x extent
    Po0, Po1 = P(cx, cy, rho + h, -a), P(cx, cy, rho + h, a)
    Pi1, Pi0 = P(cx, cy, rho - h, a), P(cx, cy, rho - h, -a)
    fill += (f"M{f(Po0[0])} {f(Po0[1])}A{f(rho + h)} {f(rho + h)} 0 0 1 {f(Po1[0])} {f(Po1[1])}"
             f"A{f(h)} {f(h)} 0 0 1 {f(Pi1[0])} {f(Pi1[1])}A{f(rho - h)} {f(rho - h)} 0 0 0 {f(Pi0[0])} {f(Pi0[1])}"
             f"A{f(h)} {f(h)} 0 0 1 {f(Po0[0])} {f(Po0[1])}Z")
fill += f"M{cx - 12} {cy}A12 12 0 1 0 {cx + 12} {cy}A12 12 0 1 0 {cx - 12} {cy}Z"
spec = dict(name="wifi", body="", lines=lines, dots=[[cx, cy]], tint=tint, fill=fill, fillDots=[], fillStyle="plate")
(pathlib.Path(__file__).parent / "wifi.json").write_text(json.dumps(spec, indent=1) + "\n")
print("wrote wifi.json")
