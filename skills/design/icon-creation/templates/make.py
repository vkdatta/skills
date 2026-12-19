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


def compute_fill(spec):
    """returns the spec with spec["fill"] computed from spec["knock"] (if present)"""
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
