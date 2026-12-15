"""One command: spec -> six SVGs + preview.   python make.py spec.json out/

If the spec has a "knock" block and shapely/svgelements are installed, the fill is
(re)computed first (see knockout.py). Otherwise the spec's stored "fill" is used.
"""
import json, sys, pathlib, tempfile
import build_icons

def main(spec_path, out_dir):
    spec = json.loads(pathlib.Path(spec_path).read_text(encoding="utf-8"))
    if "knock" in spec:
        try:
            import knockout
            spec["fill"] = knockout.knock(spec)
        except ImportError:
            if "fill" not in spec:
                sys.exit("knock needs: pip install shapely svgelements")
    with tempfile.TemporaryDirectory() as t:
        p = pathlib.Path(t) / "spec.json"
        p.write_text(json.dumps(spec), encoding="utf-8")
        build_icons.main(str(p), out_dir)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
