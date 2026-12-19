"""geom.py - geometry toolkit for icon-creation.  numpy + opencv-python only (no shapely needed).

  parse(d)                 SVG path string -> normalised absolute segments (M L C Q A Z)
  xf(segs, s, dx, dy)      uniform scale about (ox, oy), then shift
  to_d(segs)               segments -> path string
  flatten(segs)            segments -> [(points, closed)]
  Raster(res)              boolean ops on a 256-unit canvas rasterised at `res` px per unit:
                           polys, strokes, disc, grow, close, trace, dist_between ...
  knock(spec_knock, ...)   the `knock` block of a spec (plate, grow, close, add, holes, cuts) -> mask

The same `knock` semantics as templates/knockout.py (shapely), so every spec in library/ builds
identically with or without shapely.  Run `python3 geom.py` for a self-test.
"""
import math, re, os
import numpy as np
try:
    import cv2
except ImportError:                                    # pragma: no cover
    cv2 = None

GRID = 256


def f(v):
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def P(cx, cy, r, phi):
    """point on a circle; phi in degrees, 0 = up, clockwise"""
    a = math.radians(phi)
    return (cx + r * math.sin(a), cy - r * math.cos(a))


# ------------------------------------------------------------------ path parsing
_TOK = re.compile(r"([MmLlHhVvCcSsQqTtAaZz])|([-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?)")


def parse(d):
    """-> list of ('M',x,y) ('L',x,y) ('C',x1,y1,x2,y2,x,y) ('Q',x1,y1,x,y) ('A',rx,ry,rot,large,sweep,x,y) ('Z',)"""
    toks = [(m.group(1), m.group(2)) for m in _TOK.finditer(d)]
    segs, i, cmd = [], 0, None
    x = y = sx = sy = 0.0
    lc = None                                           # last control point for S / T
    n = len(toks)

    def num():
        nonlocal i
        if i >= n or toks[i][1] is None:
            raise ValueError(f"bad path data near token {i}: {d[:80]!r}")
        v = float(toks[i][1]); i += 1
        return v

    while i < n:
        if toks[i][0]:
            cmd = toks[i][0]; i += 1
            if cmd in "Zz":
                segs.append(("Z",)); x, y = sx, sy; lc = None
                continue
        if cmd is None:
            raise ValueError("path must start with M")
        rel, C = cmd.islower(), cmd.upper()
        ox, oy = (x, y) if rel else (0.0, 0.0)
        if C == "M":
            x, y = ox + num(), oy + num(); sx, sy = x, y
            segs.append(("M", x, y)); cmd = "l" if rel else "L"; lc = None
        elif C == "L":
            x, y = ox + num(), oy + num(); segs.append(("L", x, y)); lc = None
        elif C == "H":
            x = ox + num(); segs.append(("L", x, y)); lc = None
        elif C == "V":
            y = oy + num(); segs.append(("L", x, y)); lc = None
        elif C == "C":
            x1, y1 = ox + num(), oy + num(); x2, y2 = ox + num(), oy + num(); nx, ny = ox + num(), oy + num()
            segs.append(("C", x1, y1, x2, y2, nx, ny)); lc = (x2, y2, "C"); x, y = nx, ny
        elif C == "S":
            if lc and lc[2] == "C":
                x1, y1 = 2 * x - lc[0], 2 * y - lc[1]
            else:
                x1, y1 = x, y
            x2, y2 = ox + num(), oy + num(); nx, ny = ox + num(), oy + num()
            segs.append(("C", x1, y1, x2, y2, nx, ny)); lc = (x2, y2, "C"); x, y = nx, ny
        elif C == "Q":
            x1, y1 = ox + num(), oy + num(); nx, ny = ox + num(), oy + num()
            segs.append(("Q", x1, y1, nx, ny)); lc = (x1, y1, "Q"); x, y = nx, ny
        elif C == "T":
            if lc and lc[2] == "Q":
                x1, y1 = 2 * x - lc[0], 2 * y - lc[1]
            else:
                x1, y1 = x, y
            nx, ny = ox + num(), oy + num()
            segs.append(("Q", x1, y1, nx, ny)); lc = (x1, y1, "Q"); x, y = nx, ny
        elif C == "A":
            rx, ry, rot, la, sw = num(), num(), num(), num(), num()
            if la not in (0, 1) or sw not in (0, 1):
                raise ValueError("arc flags must be 0 or 1, separated by spaces")
            nx, ny = ox + num(), oy + num()
            segs.append(("A", rx, ry, rot, int(la), int(sw), nx, ny)); x, y = nx, ny; lc = None
        else:
            raise ValueError(f"unsupported command {cmd}")
    return segs


def xf(segs, s=1.0, dx=0.0, dy=0.0, ox=0.0, oy=0.0):
    """scale about (ox, oy) by s, then shift by (dx, dy)"""
    def T(a, b):
        return (ox + (a - ox) * s + dx, oy + (b - oy) * s + dy)
    out = []
    for g in segs:
        k = g[0]
        if k in "ML":
            out.append((k, *T(g[1], g[2])))
        elif k == "C":
            out.append(("C", *T(g[1], g[2]), *T(g[3], g[4]), *T(g[5], g[6])))
        elif k == "Q":
            out.append(("Q", *T(g[1], g[2]), *T(g[3], g[4])))
        elif k == "A":
            out.append(("A", g[1] * s, g[2] * s, g[3], g[4], g[5], *T(g[6], g[7])))
        else:
            out.append(g)
    return out


def to_d(segs):
    out = ""
    for g in segs:
        k = g[0]
        if k in "ML":
            out += f"{k}{f(g[1])} {f(g[2])}"
        elif k == "C":
            out += "C" + " ".join(f(v) for v in g[1:])
        elif k == "Q":
            out += "Q" + " ".join(f(v) for v in g[1:])
        elif k == "A":
            out += f"A{f(g[1])} {f(g[2])} {f(g[3])} {g[4]} {g[5]} {f(g[6])} {f(g[7])}"
        else:
            out += "Z"
    return out


def tr(d, s=1.0, dx=0.0, dy=0.0, ox=0.0, oy=0.0):
    """transform a path string (convenience)"""
    return to_d(xf(parse(d), s, dx, dy, ox, oy)) if d else ""


def _arc_centre(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    rx, ry = abs(rx), abs(ry)
    ph = math.radians(phi); c, s = math.cos(ph), math.sin(ph)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = c * dx + s * dy, -s * dx + c * dy
    lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
    if lam > 1:
        rx *= math.sqrt(lam); ry *= math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    co = math.sqrt(max(0, num / den)) if den else 0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a
    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    return cx, cy, rx, ry, ph, t1, dt


def flatten(segs, step=0.25):
    """-> [(points, closed)]  sampled every ~`step` units"""
    subs, cur, closed = [], [], False
    x = y = 0.0
    for g in segs:
        k = g[0]
        if k == "M":
            if cur: subs.append((cur, closed))
            cur, closed = [(g[1], g[2])], False; x, y = g[1], g[2]
        elif k == "L":
            cur.append((g[1], g[2])); x, y = g[1], g[2]
        elif k == "C":
            _, x1, y1, x2, y2, ex, ey = g
            n = max(8, int((math.dist((x, y), (x1, y1)) + math.dist((x1, y1), (x2, y2)) + math.dist((x2, y2), (ex, ey))) / step))
            for i in range(1, n + 1):
                t = i / n; u = 1 - t
                cur.append((u**3 * x + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * ex,
                            u**3 * y + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * ey))
            x, y = ex, ey
        elif k == "Q":
            _, x1, y1, ex, ey = g
            n = max(8, int((math.dist((x, y), (x1, y1)) + math.dist((x1, y1), (ex, ey))) / step))
            for i in range(1, n + 1):
                t = i / n; u = 1 - t
                cur.append((u * u * x + 2 * u * t * x1 + t * t * ex, u * u * y + 2 * u * t * y1 + t * t * ey))
            x, y = ex, ey
        elif k == "A":
            _, rx, ry, rot, la, sw, ex, ey = g
            if rx == 0 or ry == 0 or (x == ex and y == ey):
                cur.append((ex, ey))
            else:
                cx, cy, rx, ry, ph, t1, dt = _arc_centre(x, y, rx, ry, rot, la, sw, ex, ey)
                n = max(6, int(abs(dt) * max(rx, ry) / step))
                for i in range(1, n + 1):
                    a = t1 + dt * i / n
                    px, py = rx * math.cos(a), ry * math.sin(a)
                    cur.append((cx + math.cos(ph) * px - math.sin(ph) * py, cy + math.sin(ph) * px + math.cos(ph) * py))
            x, y = ex, ey
        else:  # Z
            closed = True
            if cur: x, y = cur[0]
    if cur: subs.append((cur, closed))
    return subs


def bbox(segs):
    pts = [p for sub, _ in flatten(segs) for p in sub]
    if not pts: return None
    xs, ys = zip(*pts)
    return min(xs), min(ys), max(xs), max(ys)


# ------------------------------------------------------------------ raster boolean ops
class Raster:
    """Boolean ops on the 256-unit canvas at `res` px per unit.  Masks are bool arrays."""

    def __init__(self, res=16):
        if cv2 is None:
            raise SystemExit("geom needs opencv: pip install opencv-python-headless numpy "
                             "(or pip install shapely svgelements and use knockout.py)")
        self.res = res
        self.n = GRID * res

    def blank(self):
        return np.zeros((self.n, self.n), bool)

    def _ip(self, pts):
        return np.round(np.array(pts) * self.res).astype(np.int32)

    def polys(self, segs):
        m = np.zeros((self.n, self.n), np.uint8)
        for pts, _ in flatten(segs):
            if len(pts) > 2:
                cv2.fillPoly(m, [self._ip(pts)], 255)
        return m > 0

    def disc(self, cx, cy, r):
        m = np.zeros((self.n, self.n), np.uint8)
        cv2.circle(m, (int(round(cx * self.res)), int(round(cy * self.res))), int(round(r * self.res)), 255, -1)
        return m > 0

    def strokes(self, segs, width):
        """round-capped, round-joined stroke of every sub-path (closed ones include the closing edge)"""
        img = np.full((self.n, self.n), 255, np.uint8)
        any_ = False
        for pts, closed in flatten(segs):
            a = self._ip(pts + ([pts[0]] if closed else []))
            if len(a) == 1:
                a = np.vstack([a, a])
            cv2.polylines(img, [a], False, 0, 1, lineType=cv2.LINE_8); any_ = True
        if not any_:
            return self.blank()
        dt = cv2.distanceTransform(img, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        return dt <= width / 2 * self.res

    def grow(self, m, r):
        u = np.where(m, 0, 255).astype(np.uint8)
        return cv2.distanceTransform(u, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) <= r * self.res

    def shrink(self, m, r):
        u = np.where(m, 255, 0).astype(np.uint8)
        return cv2.distanceTransform(u, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) > r * self.res

    def close(self, m, r):
        """round concave corners with radius r"""
        return self.shrink(self.grow(m, r), r)

    def open(self, m, r):
        """round convex corners with radius r"""
        return self.grow(self.shrink(m, r), r)

    def dist_between(self, a, b):
        """minimum distance (units) between two masks"""
        if not a.any() or not b.any():
            return 1e9
        u = np.where(a, 0, 255).astype(np.uint8)
        dt = cv2.distanceTransform(u, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        return float(dt[b].min()) / self.res

    def bbox(self, m):
        ys, xs = np.where(m)
        if not len(xs): return None
        return xs.min() / self.res, ys.min() / self.res, (xs.max() + 1) / self.res, (ys.max() + 1) / self.res

    def trace(self, m, eps=0.05, min_area=0.2):
        """mask -> path data (evenodd: outer rings and holes)"""
        cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        out = ""
        for c in cs:
            if cv2.contourArea(c) < min_area * self.res * self.res:
                continue
            a = cv2.approxPolyDP(c, eps * self.res, True).reshape(-1, 2)
            if len(a) < 3:
                continue
            pts = (a + 0.5) / self.res
            out += "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + "Z"
        return out


_FINE = None


def fine():
    global _FINE
    if _FINE is None:
        _FINE = Raster(int(os.environ.get("ICON_RES", 16)))
    return _FINE


def knock(k, R=None, s=1.0, dx=0.0, dy=0.0, ox=0.0, oy=0.0, circle_r=None):
    """Evaluate a spec `knock` block -> bool mask.
    Optional transform (scale s about (ox,oy), then shift dx,dy) is applied to every path, which is
    how combo.py moves and scales a base icon.  Same fields as knockout.py:
    plate, grow, close, add, addWidth, holes, cuts, cutWidth, cutScale, cutDy
    (+ closeAfter: round concave corners after `add`, before `holes`)."""
    R = R or fine()
    T = lambda d: xf(parse(d), s, dx, dy, ox, oy)
    g = R.polys(T(k["plate"]))
    if k.get("grow"): g = R.grow(g, k["grow"])
    if k.get("close"): g = R.close(g, k["close"])
    if k.get("add"): g |= R.strokes(T(k["add"]), k.get("addWidth", 16))
    if k.get("closeAfter"): g = R.close(g, k["closeAfter"])       # round the joins made by `add`
    if k.get("holes"): g &= ~R.polys(T(k["holes"]))
    if k.get("cuts"):
        c = parse(k["cuts"])
        c = xf(c, k.get("cutScale", 1), 0, k.get("cutDy", 0), 128, 128)     # same as knockout.py
        c = xf(c, s, dx, dy, ox, oy)
        # knockout.py scales the stroked polygon, so the cut width shrinks with cutScale too
        g &= ~R.strokes(c, k.get("cutWidth", 12) * k.get("cutScale", 1))
    return g


def knock_path(spec, R=None, **kw):
    R = R or fine()
    return R.trace(knock(spec["knock"], R, **kw))


if __name__ == "__main__":
    # self-test: path round trip + a circle
    d = "M10 10L50 10A20 20 0 0 1 70 30V60H10Z"
    assert to_d(parse(d)).count("A") == 1
    R = Raster(8)
    m = R.disc(128, 128, 50)
    assert abs(m.sum() / 64 - math.pi * 2500) < 120
    print("geom ok")
