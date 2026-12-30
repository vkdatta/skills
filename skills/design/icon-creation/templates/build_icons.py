import json, re, sys, pathlib

WEIGHTS = {"thin": (8, 8), "light": (12, 10), "regular": (16, 12), "bold": (20, 14)}
STYLES = ["thin", "light", "regular", "bold", "fill", "duotone"]

def num(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")

def narrow(d, factor, centre):
    """Narrow a path horizontally. Absolute M L H V C Q A Z commands only."""
    if re.search(r"[a-df-z]", d):
        raise ValueError("slim needs absolute path commands")
    out = ""
    for cmd, args in re.findall(r"([MLHVCQAZ])([^MLHVCQAZ]*)", d):
        n = [float(v) for v in re.findall(r"-?[\d.]+", args)]
        xs = {"H": range(len(n)), "V": [], "A": range(5, len(n), 7)}.get(cmd, range(0, len(n), 2))
        for i in xs:
            n[i] = round(centre + (n[i] - centre) * factor, 1)
        out += cmd + " ".join(f"{v:g}" for v in n)
    return out

def circle(x, y, r):
    return f"M{num(x - r)} {num(y)}A{num(r)} {num(r)} 0 1 0 {num(x + r)} {num(y)}A{num(r)} {num(r)} 0 1 0 {num(x - r)} {num(y)}Z"

def svg(inner, grid):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(grid)} {num(grid)}" '
            f'fill="currentColor">{inner}</svg>\n')

def draw(spec, style):
    grid = spec.get("grid", 256)
    k = grid / 256
    if style in ("fill", "duotone") and spec.get("heads"):      # arrows / chevrons: real triangles
        heads = spec["heads"]
        width = WEIGHTS["regular"][0] * spec.get("strokeScale", 1) * k
        inner = (f'<path opacity="0.2" d="{heads}"/>' if style == "duotone"
                 else f'<path fill-rule="evenodd" d="{heads}"/>')
        inner += (f'<path fill="none" stroke="currentColor" stroke-width="{num(width)}" '
                  f'stroke-linecap="round" stroke-linejoin="round" d="{heads}{spec.get("headLines", "")}"/>')
        return svg(inner, grid)
    if style == "fill":
        dot = WEIGHTS["regular"][1]
        factor = spec.get("slim")
        if factor:
            mid = grid / 2
            edge = narrow(spec["body"], factor, mid)
            dot = 10
            spec = {**spec, "edge": edge,
                    "fill": edge + narrow(spec.get("hole", ""), factor, mid),
                    "dots": [[mid + (x - mid) * factor, y] for x, y in spec.get("dots", [])]}
        fill_d = spec["fill"]
        cut_r = spec.get("cutR", 11)
        for x, y in spec.get("cutDots", []):
            x = mid + (x - mid) * factor if factor else x
            fill_d += circle(x, y, cut_r)
        inner = f'<path fill-rule="evenodd" d="{fill_d}"/>'
        if "body" not in spec:
            return svg(inner, grid)
        width = spec.get("fillWidth", WEIGHTS["regular"][0]) * k
        edge = spec.get("edge")
        if edge:
            inner += (f'<path fill="none" stroke="currentColor" stroke-width="{num(8 * k)}" '
                      f'stroke-linecap="round" stroke-linejoin="round" d="{edge}"/>')
        extra = spec.get("fillLines")
        if extra:
            inner += (f'<path fill="none" stroke="currentColor" stroke-width="{num(width)}" '
                      f'stroke-linecap="round" stroke-linejoin="round" d="{extra}"/>')
        for x, y in spec.get("fillDots", spec.get("dots", [])):
            inner += f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(dot * k)}"/>'
        return svg(inner, grid)
    weight = "regular" if style == "duotone" else style
    scale = spec.get("strokeScale", 1)      # heavier source sets (24-grid stroke 2 = 4/3)
    data = {**spec, **spec.get("bold", {})} if style == "bold" else spec
    width, radius = WEIGHTS[weight]
    inner = ""
    if style == "duotone":
        inner += f'<path opacity="0.2" d="{data.get("tint", data.get("body", ""))}"/>'
    d = data.get("body", "") + data.get("lines", "")
    if d:
        inner += (f'<path fill="none" stroke="currentColor" stroke-width="{num(width * scale * k)}" '
                  f'stroke-linecap="{"butt" if spec.get("caps") == "butt" else "round"}" '
                  f'stroke-linejoin="{"miter" if spec.get("caps") == "butt" else "round"}" d="{d}"/>')
    for x, y in data.get("dots", []) + data.get("cutDots", []):
        inner += f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(radius * k)}"/>'
    solid = data.get("solid", {}).get(weight)       # pre-cut filled shape of the base (combo halo mode)
    if solid:
        inner += f'<path fill-rule="evenodd" d="{solid}"/>'
    return svg(inner, grid)

def write_icon(spec, out_dir, preview=True):
    """write the six SVGs of one spec into out_dir; returns {style: svg text}"""
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cells, svgs = "", {}
    for style in STYLES:
        name = spec["name"] if style == "regular" else f'{spec["name"]}-{style}'
        code = draw(spec, style)
        svgs[style] = code
        (out / f"{name}.svg").write_text(code, encoding="utf-8")
        big = code.replace("<svg ", '<svg width="96" height="96" ', 1)
        small = code.replace("<svg ", '<svg width="24" height="24" ', 1)
        cells += f"<figure>{big}{small}<figcaption>{name}</figcaption></figure>"
    if preview:
        page = ('<!doctype html><meta charset="utf-8"><style>body{display:flex;flex-wrap:wrap;gap:24px;'
                'font-family:system-ui;padding:24px;color:#111;background:#fff}figure{margin:0;text-align:center}'
                'svg{margin:8px}'
                "@font-face{font-family:'classy';src:url('https://vkfonts.storage.googleapis.com/classy.woff2') format('woff2');"
                'font-weight:normal;font-style:normal}</style>' + cells)
        (out / "preview.html").write_text(page, encoding="utf-8")
    return svgs


def main(spec_path, out_dir):
    spec = json.loads(pathlib.Path(spec_path).read_text(encoding="utf-8"))
    write_icon(spec, out_dir)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
