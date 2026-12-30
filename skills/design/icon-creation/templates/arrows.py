"""arrows.py - six weights for stroked arrows and chevrons, with real triangles in fill and duotone.

    python3 arrows.py source.svg|selection.html OUT/

Thin, light, regular and bold keep the source strokes. In fill and duotone every chevron / arrowhead
(a three point subpath) is closed into a triangle: solid in fill, outlined and tinted in duotone.
Stems stop at the triangle base, stacked triangles are spread apart and dots are kept clear.
Source: 24-grid stroke 2 artwork, which is the bold weight (strokeScale 16/15).
"""
import math, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build_icons

TOKEN = re.compile(r"[A-Za-z]|-?(?:\d+\.?\d*|\.\d+)")
GAP = 3.5           # centreline gap between two triangles, 24 grid


def subpaths(d):
    """-> [(points or None if curved, text)] with every subpath rewritten to start with an absolute M"""
    out, x, y, sx, sy, cmd = [], 0.0, 0.0, 0.0, 0.0, ""
    t = TOKEN.findall(d); i = 0
    size = {"M": 2, "L": 2, "H": 1, "V": 1, "A": 7, "C": 6, "S": 4, "Q": 4, "T": 2, "Z": 0}
    while i < len(t):
        if t[i].isalpha():
            cmd = t[i]; i += 1
        c, rel = cmd.upper(), cmd.islower()
        a = [float(v) for v in t[i:i + size[c]]]; i += size[c]
        if c == "M":
            x, y = (x + a[0], y + a[1]) if rel else (a[0], a[1])
            sx, sy = x, y
            out.append([[(x, y)], f"M{x:g} {y:g}"])
            cmd = "l" if rel else "L"
            continue
        if c == "Z":
            x, y = sx, sy; out[-1][1] += "Z"; out[-1][0] = None
            continue
        if c == "H": x = x + a[0] if rel else a[0]
        elif c == "V": y = y + a[0] if rel else a[0]
        else: x, y = (x + a[-2], y + a[-1]) if rel else (a[-2], a[-1])
        out[-1][1] += cmd + " ".join(f"{v:g}" for v in a)
        if c not in "LHV": out[-1][0] = None
        elif out[-1][0] is not None: out[-1][0].append((x, y))
    return [tuple(s) for s in out]


def is_head(p):
    return (p is not None and len(p) == 3 and abs(math.dist(p[0], p[1]) - math.dist(p[1], p[2])) < 0.1
            and math.dist(p[0], p[2]) > 1)


def spread(heads):
    """push apart two triangles that would touch (stacked chevrons)"""
    for i, a in enumerate(heads):
        for b in heads[i + 1:]:
            for ax in (0, 1):
                other = 1 - ax
                if min(max(p[other] for p in a), max(p[other] for p in b)) <= max(min(p[other] for p in a), min(p[other] for p in b)):
                    continue
                lo, hi = sorted((a, b), key=lambda h: min(p[ax] for p in h))
                gap = min(p[ax] for p in hi) - max(p[ax] for p in lo)
                if 0 <= gap < GAP:
                    for h, s in ((lo, -1), (hi, 1)):
                        for p in h: p[ax] += s * (GAP - gap) / 2


def spec(name, paths):
    subs = [s for d in paths for s in subpaths(d)]
    heads = [[list(q) for q in p] for p, _ in subs if is_head(p)]
    originals = [[tuple(q) for q in h] for h in heads]
    others = [(p, d) for p, d in subs if not is_head(p)]
    spread(heads)
    for h in heads:                                   # dot next to a base: shallower head, dot moved away
        a, apex, b = h
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        depth = math.dist((mx, my), apex)
        ux, uy = (apex[0] - mx) / depth, (apex[1] - my) / depth
        for n, (p, d) in enumerate(others):
            if p and len(p) == 2 and math.dist(*p) < 0.1 and math.dist(p[0], (mx, my)) < 2:
                for q in (a, b): q[0] += ux; q[1] += uy
                x, y = p[0][0] - 0.75 * ux, p[0][1] - 0.75 * uy
                others[n] = ([(x, y), (x + 0.01, y)], f"M{x:g} {y:g}h.01")
    stems = []
    for p, d in others:                               # a stem that ends at a tip stops at the base
        end = re.search(r"[HhVv]-?[\d.]+$", d)
        if end and abs(float(end[0][1:])) > 1:        # not a .01 dot
            tip = endpoint(d)
            for old, h in zip(originals, heads):
                base = ((h[0][0] + h[2][0]) / 2, (h[0][1] + h[2][1]) / 2)
                if math.dist(tip, old[1]) < 0.1:
                    d = d[:end.start()] + f"L{base[0]:g} {base[1]:g}"
                    break
        stems.append(d)
    return {"name": name, "grid": 24, "strokeScale": 16 / 15, "lines": "".join(d for _, d in subs),
            "heads": "".join("M" + "L".join(f"{x:g} {y:g}" for x, y in h) + "Z" for h in heads),
            "headLines": "".join(stems)}


def endpoint(d):
    """end of one absolute-M subpath"""
    x = y = 0.0
    for cmd, args in re.findall(r"([A-Za-z])([^A-Za-z]*)", d):
        a = [float(v) for v in TOKEN.findall(args)]
        c, rel = cmd.upper(), cmd.islower()
        if c == "H": x = x + a[-1] if rel else a[-1]
        elif c == "V": y = y + a[-1] if rel else a[-1]
        elif a: x, y = (x + a[-2], y + a[-1]) if rel else (a[-2], a[-1])
    return x, y


def read(path):
    """-> {name: [path data]} from a .svg file or a selection .html"""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    blocks = re.findall(r"(<svg .*?</svg>)\s*<div>(.*?)</div>", text, re.S) or [(text, pathlib.Path(path).stem)]
    return {n: re.findall(r'\sd="([^"]+)"', s) for s, n in blocks}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for name, paths in read(sys.argv[1]).items():
        build_icons.write_icon(spec(name, paths), sys.argv[2])
