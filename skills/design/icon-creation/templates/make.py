"""One command: spec -> six SVGs + preview.   python3 make.py spec.json out/

A spec with a "knock" block gets its fill computed first:
  1. shapely + svgelements, if installed (knockout.py)   2. otherwise OpenCV (geom.py).
Both implement the same knock semantics.  Set ICON_KNOCK=raster to force the OpenCV path.
Without a knock block the spec's stored "fill" is used.
(`python3 icons.py build spec.json out/` does the same; icons.py has the other tools.)
"""
import json, os, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))     # works under python -I too
import build_icons


PLATE = ("M68 16H188A52 52 0 0 1 240 68V188A52 52 0 0 1 188 240H68A52 52 0 0 1 16 188V68"
         "A52 52 0 0 1 68 16Z")


def is_open(spec):
    """True when there is nothing to fill: the fill is then a solid plate with the glyph cut out"""
    if "fillStyle" in spec:
        return spec["fillStyle"] == "plate"
    return not (spec.get("body") or spec.get("fill") or spec.get("knock", {}).get("plate"))


def plate_fill(spec):
    """rounded square minus the glyph, scaled to fit and centred; cut strokes 14 wide"""
    import geom
    lines = (spec.get("body") or "") + (spec.get("lines") or "")
    solid = spec.get("solid", {}).get("regular", "")
    for x, y, *_ in spec.get("dots", []) + spec.get("cutDots", []):
        solid += build_icons.circle(x, y, 12)
    x0, y0, x1, y1 = geom.bbox(geom.parse(lines + solid))
    s = min(0.72, 164 / max(x1 - x0, y1 - y0))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    move = lambda d: geom.tr(d, s, 128 - cx, 128 - cy, cx, cy) if d else ""
    R = geom.fine()
    return R.trace(geom.knock({"plate": PLATE, "holes": move(solid), "cuts": move(lines), "cutWidth": 14}, R))


def compute_fill(spec):
    """returns the spec with spec["fill"] computed from spec["knock"] (if present)"""
    if spec.get("heads"):                  # arrows / chevrons carry their own triangles
        return spec
    if is_open(spec):
        spec["fill"] = plate_fill(spec)
        for key in ("knock", "fillLines", "edge"):
            spec.pop(key, None)
        spec["fillDots"] = []
        spec.pop("body", None)            # build_icons then writes the fill path alone
        spec.setdefault("lines", "")
        return spec
    if "knock" not in spec:
        if "fill" not in spec:
            sys.exit("spec needs either a knock block or a fill path")
        return spec
    if os.environ.get("ICON_KNOCK") != "raster":
        try:
            import knockout
            spec["fill"] = knockout.knock(spec)
            return spec
        except ImportError:
            pass
    import geom
    spec["fill"] = geom.knock_path(spec)
    return spec


def main(spec_path, out_dir):
    spec = compute_fill(json.loads(pathlib.Path(spec_path).read_text(encoding="utf-8")))
    build_icons.write_icon(spec, out_dir)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
