"""check.py - verify, preview and pack an icon folder.

    python3 check.py all   DIR [--png sheet.png] [--strict]   lint + bbox + contact sheet  (the one to run)
    python3 check.py lint  DIR                       clean-output rules, six styles present, stroke widths
    python3 check.py bbox  DIR [--strict]            rendered outer edges: error if clipped (outside 0..256), warning outside 8..248;
                                                     --strict makes 8..248 an error (combos use it)
    python3 check.py sheet DIR sheet.png [names]     contact sheet: every icon x six weights, 96 px + 24 px
    python3 check.py zoom  DIR out.png names styles  big view, e.g. zoom out/ z.png wifi-add,wifi-lock regular,fill,bold
    python3 check.py pack  DIR name.zip              flat zip of the SVGs

Exit code 1 when lint or bbox finds an error.  Rendering uses Playwright/Chromium (pre-installed in the
workspace); without it, sheet writes the .html only and bbox is skipped.
"""
import io, pathlib, re, sys, zipfile
import xml.etree.ElementTree as ET

STYLES = ["thin", "light", "", "bold", "fill", "duotone"]          # "" = regular
SUFFIX = {"thin": "-thin", "light": "-light", "": "", "bold": "-bold", "fill": "-fill", "duotone": "-duotone"}
STROKE = {"thin": "8", "light": "12", "": "16", "bold": "20", "duotone": "16"}
BAD_TAGS = {"title", "desc", "metadata", "style", "script", "defs", "linearGradient", "radialGradient",
            "filter", "image", "marker", "foreignObject", "use", "symbol"}
BAD_ATTRS = {"id", "class", "style"}


def svg_files(d):
    return sorted(p for p in pathlib.Path(d).rglob("*.svg"))


def groups(d):
    """-> {icon name: {style: path}}"""
    g = {}
    for p in svg_files(d):
        m = re.match(r"(.+?)-(thin|light|bold|fill|duotone)$", p.stem)
        name, style = (m.group(1), m.group(2)) if m else (p.stem, "")
        g.setdefault(name, {})[style] = p
    return g


# ---------------------------------------------------------------- lint
def grid_unit(svg):
    """viewBox size relative to the 256 grid"""
    m = re.search(r'viewBox="0 0 (\d+)', svg)
    return int(m[1]) / 256 if m else 1


def lint(d):
    errs = []
    for name, st in groups(d).items():
        for s in STYLES:
            if s not in st:
                errs.append(f"{name}: missing {SUFFIX[s] or 'regular'} file")
    scales = {}
    for name, st in groups(d).items():
        w = re.search(r'stroke-width="([\d.]+)"', st[""].read_text()) if "" in st else None
        unit = grid_unit(st[""].read_text()) if "" in st else 1
        scales[name] = float(w[1]) / (16 * unit) if w and float(w[1]) > 16 * unit + 0.05 else 1
    for p in svg_files(d):
        txt = p.read_text(encoding="utf-8")
        try:
            root = ET.fromstring(txt)
        except ET.ParseError as e:
            errs.append(f"{p.name}: not valid XML ({e})"); continue
        if not root.tag.endswith("svg"):
            errs.append(f"{p.name}: root is not <svg>"); continue
        if not re.fullmatch(r"0 0 \d+ \d+", root.get("viewBox", "")):
            errs.append(f"{p.name}: bad viewBox")
        style = (re.match(r".+?-(thin|light|bold|fill|duotone)$", p.stem) or [None, ""])[1]
        in_mask = set()
        for el in root.iter():
            tag = el.tag.split("}")[-1]
            if tag in BAD_TAGS: errs.append(f"{p.name}: <{tag}> not allowed")
            for a, v in el.attrib.items():
                a = a.split("}")[-1]
                if (a in BAD_ATTRS and not (a == "id" and tag == "mask")) or a.startswith("data-"): errs.append(f"{p.name}: attribute {a} not allowed")
                if a in ("fill", "stroke") and v not in ("none", "currentColor") and not (tag in ("rect", "circle", "path", "text", "g") and v in ("#fff", "#000", "white", "black")):
                    errs.append(f"{p.name}: {a}={v!r} (colour must be currentColor)")
                if a == "opacity" and style != "duotone":
                    errs.append(f"{p.name}: opacity only belongs in duotone")
                if tag != "text" and (a == "stroke-width" and style in STROKE or (a == "stroke-width" and style == "")):
                    scale = scales.get(re.sub(r"-(thin|light|bold|fill|duotone)$", "", p.stem), 1)
                    unit = grid_unit(txt)
                    if abs(float(v) - float(STROKE[style]) * scale * unit) > 0.05 * unit:
                        errs.append(f"{p.name}: stroke-width {v}, expected {STROKE[style]}")
            if tag == "text":
                if el.get("font-family") != "classy": errs.append(f"{p.name}: <text> must use font-family=\"classy\"")
                if el.get("font-weight"): errs.append(f"{p.name}: classy is set at its normal weight, drop font-weight")
        if re.search(r"<!--", txt): errs.append(f"{p.name}: comment")
        if style == "fill" and "stroke-width=\"16\"" in txt and "fill-rule" not in txt:
            errs.append(f"{p.name}: fill looks like the outline (no evenodd solid)")
    return errs


# ---------------------------------------------------------------- render helpers
def _playwright():
    try:
        from playwright.sync_api import sync_playwright
        return sync_playwright
    except ImportError:
        return None


def bbox(d, strict=False, tol=0.5):
    sp = _playwright()
    if not sp:
        print("  (playwright not available: bbox skipped)"); return []
    import numpy as np
    from PIL import Image
    errs, rows = [], []
    warns = []
    with sp() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 512, "height": 512})
        for name, st in groups(d).items():
            box = {}
            for s in STYLES:
                if s not in st: continue
                svg = st[s].read_text().replace("<svg ", '<svg width="512" height="512" style="color:#000" ', 1)
                pg.set_content(f'<body style="margin:0;background:#fff">{svg}')
                a = np.array(Image.open(io.BytesIO(pg.screenshot())).convert("L"))
                ys, xs = np.where(a < 250)
                box[s] = (xs.min() / 2, ys.min() / 2, (xs.max() + 1) / 2, (ys.max() + 1) / 2)
                x0, y0, x1, y1 = box[s]
                lim = 8 if strict else 0
                if x0 < lim - tol or y0 < lim - tol or x1 > 256 - lim + tol or y1 > 256 - lim + tol:
                    errs.append(f"{name}{SUFFIX[s]}: outer edge {tuple(round(float(v), 1) for v in box[s])} outside {lim}..{256 - lim}"
                                + ("" if strict else " (clipped)"))
                elif x0 < 8 - tol or y0 < 8 - tol or x1 > 248 + tol or y1 > 248 + tol:
                    warns.append(f"{name}{SUFFIX[s]}: outer edge {tuple(round(float(v), 1) for v in box[s])} beyond 8..248 "
                                 "(fine only for protruding tips: stem, fuse, ground line)")
            if "" in box and "fill" in box:
                r, fl = box[""], box["fill"]
                plate = abs(fl[0] - 16) < 1 and abs(fl[2] - 240) < 1
                if not plate and (fl[0] > r[0] + 6 or fl[1] > r[1] + 6 or fl[2] < r[2] - 6 or fl[3] < r[3] - 6):
                    errs.append(f"{name}: fill is smaller than regular {tuple(round(v) for v in fl)} vs {tuple(round(v) for v in r)}")
            rows.append((name, box))
        b.close()
    for name, box in rows:
        r = box.get("", None)
        if r: print(f"  {name:28s} regular x {r[0]:5.1f}-{r[2]:5.1f}  y {r[1]:5.1f}-{r[3]:5.1f}")
    for w in warns: print("  warning", w)
    return errs


def sheet(d, png, names=None, cols=STYLES):
    g = groups(d)
    names = names or sorted(g)
    rows = ""
    for n in names:
        cells = ""
        for s in cols:
            if s not in g[n]:
                cells += "<td></td>"; continue
            svg = g[n][s].read_text()
            cells += (f'<td>{svg.replace("<svg ", chr(60) + "svg width=112 height=112 ", 1).replace(chr(60) + "svg", "<svg", 1)}'
                      f'<div>{svg.replace("<svg ", "<svg width=24 height=24 ", 1)}</div></td>')
        rows += f"<tr><th>{n}</th>{cells}</tr>"
    head = "".join(f'<th style="text-align:center">{s or "regular"}</th>' for s in cols)
    html = ("<!doctype html><meta charset=utf-8><style>body{margin:0;padding:16px;background:#fff;color:#111;font:12px system-ui}"
            "table{border-collapse:collapse}td,th{padding:6px 10px;text-align:center;border-bottom:1px solid #eee}"
            "th{text-align:left;font-weight:500;width:130px}td div{margin-top:2px}td svg{background:#f4f4f4}"
            f"</style><table><tr><th></th>{head}</tr>{rows}</table>")
    png = pathlib.Path(png)
    png.with_suffix(".html").write_text(html)
    sp = _playwright()
    if not sp:
        print(f"  wrote {png.with_suffix('.html')} (no playwright: open it in a browser)"); return
    with sp() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1000, "height": 600}, device_scale_factor=1.5)
        pg.set_content(html); pg.screenshot(path=str(png), full_page=True); b.close()
    print(f"  contact sheet: {png}")


def zoom(d, png, names, styles, size=300):
    g = groups(d)
    cells = ""
    for n in names:
        for s in styles:
            s = "" if s == "regular" else s
            svg = g[n][s].read_text().replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)
            cells += f"<div>{svg}<p>{n} {s or 'regular'}</p></div>"
    html = ("<!doctype html><meta charset=utf-8><style>body{margin:8px;display:flex;flex-wrap:wrap;gap:8px;font:11px system-ui}"
            "div{text-align:center}svg{background:#f4f4f4}p{margin:2px}</style>" + cells)
    sp = _playwright()
    if not sp:
        pathlib.Path(png).with_suffix(".html").write_text(html); print("no playwright; wrote html"); return
    with sp() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1260, "height": 400})
        pg.set_content(html); pg.screenshot(path=str(png), full_page=True); b.close()
    print(f"  zoom: {png}")


def pack(d, zipname):
    files = [p for p in svg_files(d)]
    with zipfile.ZipFile(zipname, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, p.name)
    print(f"  {len(files)} files -> {zipname}")


def run_all(d, png=None, strict=False):
    d = pathlib.Path(d)
    print("lint"); e1 = lint(d)
    for e in e1: print("  ERROR", e)
    print("bbox"); e2 = bbox(d, strict)
    for e in e2: print("  ERROR", e)
    print("sheet"); sheet(d, png or d.parent / f"{d.name}-sheet.png")
    n = len(groups(d))
    print(f"{n} icons, {len(svg_files(d))} files, {len(e1) + len(e2)} errors")
    return not (e1 or e2)


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    cmd, d = a[0], a[1]
    if cmd == "all":
        png = a[a.index("--png") + 1] if "--png" in a else None
        sys.exit(0 if run_all(d, png, "--strict" in a) else 1)
    elif cmd == "lint":
        e = lint(d); [print("ERROR", x) for x in e]; print("lint ok" if not e else f"{len(e)} errors"); sys.exit(1 if e else 0)
    elif cmd == "bbox":
        e = bbox(d, "--strict" in a); [print("ERROR", x) for x in e]; sys.exit(1 if e else 0)
    elif cmd == "sheet":
        sheet(d, a[2], a[3].split(",") if len(a) > 3 else None)
    elif cmd == "zoom":
        zoom(d, a[2], a[3].split(","), a[4].split(","))
    elif cmd == "pack":
        pack(d, a[2])
    else:
        sys.exit(__doc__)
