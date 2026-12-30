"""icons.py - the one entry point.   python3 templates/icons.py <command> ...

  trace  IMG NAME OUT/            approved line-art image -> OUT/NAME.json + overlay (see img2svg.py)
  build  SPEC.json OUT/            one icon, six weights            (= make.py)
  combo  COMBO.json OUT/           base + badges family, then checks (see combo.py)
  check  OUT/ [--png s.png] [--strict]   lint + bbox + contact sheet  (see check.py)
  glyphs [BASE] [OUT/]             every badge glyph on a base, to pick one by eye (default base: bomb)
  pack   OUT/ name.zip             flat zip of the SVGs

Works under `python3 -I`.  Needs numpy + opencv for fills (shapely optional), playwright for pictures.
"""
import json, pathlib, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def main(a):
    if not a: sys.exit(__doc__)
    cmd = a[0]
    if cmd == "trace":
        import img2svg; img2svg.main(a[1:])
    elif cmd == "build" and len(a) == 3:
        import make; make.main(a[1], a[2])
        import check; check.run_all(a[2])
    elif cmd == "combo" and len(a) == 3:
        import combo, check
        combo.build(a[1], a[2])
        sys.exit(0 if check.run_all(a[2], None, True) else 1)
    elif cmd == "check" and len(a) >= 2:
        import check
        png = a[a.index("--png") + 1] if "--png" in a else None
        sys.exit(0 if check.run_all(a[1], png, "--strict" in a) else 1)
    elif cmd == "glyphs":
        import combo, check
        base = a[1] if len(a) > 1 else "bomb"
        out = pathlib.Path(a[2] if len(a) > 2 else tempfile.mkdtemp(prefix="glyphs-"))
        cj = out / "_combo.json"; out.mkdir(parents=True, exist_ok=True)
        cj.write_text(json.dumps({"base": base, "prefix": f"{base}-", "plain": "plain", "badges": "all"}))
        combo.build(cj, out); cj.unlink()
        check.sheet(out, out / "glyphs-sheet.png")
    elif cmd == "pack" and len(a) == 3:
        import check; check.pack(a[1], a[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
