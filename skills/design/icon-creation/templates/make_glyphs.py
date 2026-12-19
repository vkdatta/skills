"""Regenerates library/glyphs/*.json + index.json.  python3 make_glyphs.py

A glyph is a small badge symbol drawn around (0,0) in local units on the 256 grid, to be placed in the
corner of a base icon by combo.py.  Centreline extents are <= 34 so that, even at bold (stroke 24,
outer = centreline + 12) the badge stays inside a disc of radius 46 and the canvas.

 kind "sign"   : bodyless symbol.  Outline weights = the strokes.  Fill = solid disc with the symbol cut out.
 kind "object" : has its own body.  Fill = its own solid silhouette (knock block, local coordinates).
 fields: lines, dots, tint (closed path for duotone), bold {lines, dots}, fill {...}
"""
import json, math, pathlib, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from geom import f, P

OUT = pathlib.Path(__file__).resolve().parent.parent / "library" / "glyphs"


def circle(cx, cy, r):
    return f"M{f(cx)} {f(cy - r)}A{f(r)} {f(r)} 0 1 1 {f(cx)} {f(cy + r)}A{f(r)} {f(r)} 0 1 1 {f(cx)} {f(cy - r)}Z"


def rrect(x0, y0, x1, y1, r):
    return (f"M{f(x0 + r)} {f(y0)}H{f(x1 - r)}A{r} {r} 0 0 1 {f(x1)} {f(y0 + r)}V{f(y1 - r)}"
            f"A{r} {r} 0 0 1 {f(x1 - r)} {f(y1)}H{f(x0 + r)}A{r} {r} 0 0 1 {f(x0)} {f(y1 - r)}"
            f"V{f(y0 + r)}A{r} {r} 0 0 1 {f(x0 + r)} {f(y0)}Z")


G = {}

# ---------------------------------------------------------------- signs
G["add"] = dict(kind="sign", lines="M-34 0H34M0 -34V34")
G["remove"] = dict(kind="sign", lines="M-34 0H34")
G["close"] = dict(kind="sign", lines="M-26 -26L26 26M26 -26L-26 26")
G["check"] = dict(kind="sign", lines="M-30 2L-10 22L30 -20")
G["exclamation"] = dict(kind="sign", lines="M0 -34V-6", dots=[[0, 30]],
                        bold=dict(lines="M0 -34V-14", dots=[[0, 30]]),
                        fill=dict(cutScale=0.7, cutWidth=12, cutDots=[[0, 21, 9]]))
G["info"] = dict(kind="sign", lines="M0 6V34", dots=[[0, -30]],
                 bold=dict(lines="M0 14V34", dots=[[0, -30]]),
                 fill=dict(cutScale=0.7, cutWidth=12, cutDots=[[0, -21, 9]]))
k = math.sqrt(.5) * 12.5
sx, sy = P(0, 0, 25, 70)
G["refresh"] = dict(kind="sign",
                    lines=f"M{f(sx)} {f(sy)}A25 25 0 1 1 0 -25M{f(-k)} {f(-25 - k)}L0 -25L{f(-k)} {f(-25 + k)}",
                    fill=dict(cutScale=0.8, cutWidth=11))
G["swap"] = dict(kind="sign", lines="M-34 -18H34L20 -32M34 18H-34L-20 32",
                 bold=dict(lines="M-34 -20H34L20 -34M34 20H-34L-20 34"),
                 fill=dict(cutScale=0.82, cutWidth=11))
G["arrow-up"] = dict(kind="sign", lines="M0 34V-34M-24 -10L0 -34L24 -10")
G["arrow-down"] = dict(kind="sign", lines="M0 -34V34M-24 10L0 34L24 10")
G["arrow-left"] = dict(kind="sign", lines="M34 0H-34M-10 -24L-34 0L-10 24")
G["arrow-right"] = dict(kind="sign", lines="M-34 0H34M10 -24L34 0L10 24")

# ---------------------------------------------------------------- objects
stubs = "".join(f"M{f(P(0, 0, 22, i * 60)[0])} {f(P(0, 0, 22, i * 60)[1])}L{f(P(0, 0, 34, i * 60)[0])} {f(P(0, 0, 34, i * 60)[1])}"
                for i in range(6))
G["settings"] = dict(kind="object", lines=circle(0, 0, 22) + stubs, tint=circle(0, 0, 22),
                     fill=dict(knock=dict(plate=circle(0, 0, 30), add=stubs, addWidth=16, closeAfter=4,
                                          holes=circle(0, 0, 14))))
body = rrect(-30, -2, 30, 34, 12)
body_b = rrect(-30, -6, 30, 34, 12)
shackle = "M-18 -2V-16A18 18 0 0 1 18 -16V-2"
shackle_b = "M-18 -6V-16A18 18 0 0 1 18 -16V-6"
G["lock"] = dict(kind="object", lines=body + shackle, tint=body,
                 bold=dict(lines=body_b + shackle_b),
                 fill=dict(knock=dict(plate=body, grow=8, add=shackle, addWidth=16, closeAfter=4)))
ux, uy = P(0, -16, 18, 20)
open_sh = f"M-18 -2V-16A18 18 0 0 1 {f(ux)} {f(uy)}"
open_sh_b = f"M-18 -6V-16A18 18 0 0 1 {f(ux)} {f(uy)}"
G["unlock"] = dict(kind="object", lines=body + open_sh, tint=body,
                   bold=dict(lines=body_b + open_sh_b),
                   fill=dict(knock=dict(plate=body, grow=8, add=open_sh, addWidth=16, closeAfter=4)))
hx = -8 + 24 * math.sqrt(.5)
handle = f"M{f(hx)} {f(hx)}L32 32"
G["search"] = dict(kind="object", lines=circle(-8, -8, 24) + handle, tint=circle(-8, -8, 24),
                   fill=dict(knock=dict(plate=circle(-8, -8, 24), grow=8, add=handle, addWidth=16)))

ALIASES = {
    "plus": "add", "new": "add", "create": "add",
    "minus": "remove", "delete": "remove",
    "x": "close", "cancel": "close", "off": "close",
    "ok": "check", "done": "check", "success": "check", "verified": "check",
    "error": "exclamation", "warning": "exclamation", "alert": "exclamation", "problem": "exclamation",
    "information": "info",
    "reconnect": "refresh", "retry": "refresh", "sync": "refresh", "reload": "refresh", "rotate": "refresh",
    "proxy": "swap", "transfer": "swap", "exchange": "swap",
    "gear": "settings", "config": "settings", "cog": "settings", "preferences": "settings",
    "secure": "lock", "private": "lock", "protected": "lock", "password": "lock",
    "open": "unlock", "insecure": "unlock",
    "find": "search", "magnifier": "search", "scan": "search", "discover": "search",
    "up": "arrow-up", "upload": "arrow-up", "export": "arrow-up",
    "down": "arrow-down", "download": "arrow-down", "import": "arrow-down",
    "left": "arrow-left", "back": "arrow-left", "right": "arrow-right", "forward": "arrow-right",
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.json"):
        old.unlink()
    for name, g in G.items():
        g = {"name": name, **g}
        g.setdefault("dots", [])
        (OUT / f"{name}.json").write_text(json.dumps(g, indent=1) + "\n")
    (OUT / "index.json").write_text(json.dumps({"glyphs": sorted(G), "aliases": ALIASES}, indent=1) + "\n")
    print(len(G), "glyphs written to", OUT)
