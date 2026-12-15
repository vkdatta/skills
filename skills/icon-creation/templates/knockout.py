"""Optional authoring helper (needs: pip install shapely svgelements).

Builds the `fill` path of a spec as  plate - holes - stroked cuts, so glyph and
disc icons (currency, keyhole, bomb highlight...) get a true solid with details
cut out.  Writes the result into spec["fill"] and leaves everything else alone.

spec["knock"] = {
  "plate":  "closed path(s) of the solid, absolute or relative, any SVG commands",
  "grow":   8,        (optional) offset the plate outward; 8 turns a centreline into the regular outer edge
  "close":  8,        (optional) round concave corners with this radius
  "holes":  "closed paths cut out whole (eyes, windows)",            (optional)
  "cuts":   "open/closed strokes cut out as lines",                  (optional)
  "cutWidth": 12,
  "cutScale": 0.7,    (optional) scale the cut strokes about (128,128); glyphs inside a disc sit at about 0.7
  "cutDy": 0,         (optional) shift the cut strokes down; glyph-in-disc icons use about +8                                                    (optional, default 14)
  "add":    "extra stroked parts that stay solid (stems, fuses)",    (optional)
  "addWidth": 16                                                     (optional)
}
usage: python knockout.py spec.json [out.json]
"""
import json, sys
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from shapely.affinity import scale, translate
from svgelements import Path, Move, Close

def subpaths(d, step=0.5):
    out = []
    for sp in Path(d).as_subpaths():
        pts = []
        for seg in sp:
            if isinstance(seg, Move):
                pts.append((seg.end.x, seg.end.y)); continue
            if isinstance(seg, Close):
                continue
            n = max(2, int(seg.length(error=1e-3) / step)) if hasattr(seg, "length") else 2
            for i in range(1, n + 1):
                p = seg.point(i / n); pts.append((p.x, p.y))
        closed = any(isinstance(s, Close) for s in sp) or (len(pts) > 2 and pts[0] == pts[-1])
        out.append((pts, closed))
    return out

def polys(d):
    return unary_union([Polygon(p).buffer(0) for p, c in subpaths(d) if len(p) > 2])

def strokes(d, w):
    parts = []
    for pts, closed in subpaths(d):
        if len(pts) == 1: pts = pts * 2
        line = LineString(pts + ([pts[0]] if closed else []))
        parts.append(line.buffer(w / 2, cap_style="round", join_style="round", resolution=16))
    return unary_union(parts)

def to_path(geom, tol=0.08):
    geom = geom.simplify(tol)
    out = ""
    for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        for ring in [g.exterior, *g.interiors]:
            c = list(ring.coords)[:-1]
            out += "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in c) + "Z"
    return out.replace(".0 ", " ").replace(".0L", "L").replace(".0Z", "Z")

def knock(spec):
    k = spec["knock"]
    g = polys(k["plate"])
    if k.get("grow"): g = g.buffer(k["grow"], join_style="round", resolution=16)
    if k.get("close"): g = g.buffer(k["close"], resolution=16).buffer(-k["close"], resolution=16)
    if k.get("add"): g = g.union(strokes(k["add"], k.get("addWidth", 16)))
    if k.get("holes"): g = g.difference(polys(k["holes"]))
    if k.get("cuts"):
        c = strokes(k["cuts"], k.get("cutWidth", 12))
        if k.get("cutScale") or k.get("cutDy"):
            c = translate(scale(c, k.get("cutScale", 1), k.get("cutScale", 1), origin=(128, 128)), 0, k.get("cutDy", 0))
        g = g.difference(c)
    return to_path(g)

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1]))
    spec["fill"] = knock(spec)
    spec.pop("fillLines", None)
    json.dump(spec, open(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1], "w"), indent=1)
