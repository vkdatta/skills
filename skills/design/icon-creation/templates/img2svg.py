"""img2svg.py - approved line-art image (PNG/JPG) -> centreline spec for the six weights.

    python3 templates/img2svg.py approved.png NAME OUT/ [--threshold 128] [--size 208]
    (same as: python3 templates/icons.py trace ...)

Writes OUT/NAME.json (a normal spec: the traced drawing is the regular weight) and OUT/NAME-trace.png
(the source in grey with the traced centrelines in red).  It traces the MIDDLE of each black stroke, not its
two edges, so thin / light / bold are just other stroke widths.  Needs numpy + OpenCV only.
For black-outline art on white; photos, shading and colour are not supported.
"""
import json, math, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import cv2
import geom

NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


# ---------------------------------------------------------------- image -> skeleton
def load_ink(path, threshold):
    im = cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)
    if im is None:
        raise SystemExit(f"cannot read image {path}")
    if im.dtype != np.uint8:
        im = (im / 257).astype(np.uint8)
    if im.ndim == 3 and im.shape[2] == 4:                      # transparency -> white
        a = im[:, :, 3:] / 255.0
        im = (im[:, :, :3] * a + 255 * (1 - a)).astype(np.uint8)
    if im.ndim == 3:
        im = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    s = 1024 / max(im.shape)
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    im = cv2.copyMakeBorder(im, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=255)
    ink = im < threshold
    if not ink.any() or ink.mean() > 0.4:
        raise SystemExit("not line art: need black outlines on a white background (regenerate the image)")
    if ((im > 60) & (im < 200)).mean() > 0.08:
        print("  warning: much grey in the source (shading or texture?); check the overlay")
    return im, ink


def thin(ink):
    """one-pixel skeleton (Zhang-Suen)"""
    if hasattr(cv2, "ximgproc"):
        return cv2.ximgproc.thinning(ink.astype(np.uint8) * 255) > 0
    a = np.pad(ink.astype(np.uint8), 1)
    while True:
        changed = False
        for step in (0, 1):
            p = [np.roll(np.roll(a, -dy, 0), -dx, 1) for dy, dx in
                 ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))]
            b = sum(p)
            t = sum(((p[i] == 0) & (p[(i + 1) % 8] == 1)).astype(np.uint8) for i in range(8))
            c, d = ((p[0] * p[2] * p[4], p[2] * p[4] * p[6]) if step == 0 else
                    (p[0] * p[2] * p[6], p[0] * p[4] * p[6]))
            kill = (a == 1) & (b >= 2) & (b <= 6) & (t == 1) & (c == 0) & (d == 0)
            if kill.any():
                a[kill] = 0
                changed = True
        if not changed:
            return a[1:-1, 1:-1] > 0


# ---------------------------------------------------------------- skeleton -> strokes
def graph_paths(sk):
    """-> list of [points (x, y), end_a_key, end_b_key]; a key is a node id, or None for a closed loop"""
    pix = set(zip(*np.nonzero(sk)))

    def nbrs(p):
        y, x = p
        out = []
        for dy, dx in NB:
            q = (y + dy, x + dx)
            if q in pix and not (dy and dx and ((y + dy, x) in pix or (y, x + dx) in pix)):
                out.append(q)
        return out

    adj = {p: nbrs(p) for p in pix}
    node_of, nodes = {}, []
    for p in sorted(pix):                                      # touching junction pixels form one node
        if len(adj[p]) != 2 and p not in node_of:
            group, todo = [], [p]
            node_of[p] = len(nodes)
            while todo:
                c = todo.pop()
                group.append(c)
                if len(adj[c]) > 2:
                    for q in adj[c]:
                        if len(adj[q]) > 2 and q not in node_of:
                            node_of[q] = len(nodes)
                            todo.append(q)
            ys, xs = zip(*group)
            nodes.append((float(np.mean(xs)), float(np.mean(ys))))
    seen, paths = set(), []

    def walk(a, b):
        chain = [a, b]
        seen.update({(a, b), (b, a)})
        while chain[-1] not in node_of:
            prev, cur = chain[-2], chain[-1]
            nxt = [q for q in adj[cur] if q != prev]
            if not nxt or (cur, nxt[0]) in seen:
                break
            seen.update({(cur, nxt[0]), (nxt[0], cur)})
            chain.append(nxt[0])
        return chain

    for p in list(node_of):
        for q in adj[p]:
            if (p, q) in seen or node_of.get(q) == node_of[p]:
                continue
            c = walk(p, q)
            a, b = node_of[p], node_of.get(c[-1])
            pts = [(float(x), float(y)) for y, x in c]
            pts[0] = nodes[a]
            if b is not None:
                pts[-1] = nodes[b]
            paths.append([pts, a, b])
    for p in sorted(pix):                                      # what is left: loops without any node
        if p not in node_of and adj[p] and (p, adj[p][0]) not in seen:
            c = walk(p, adj[p][0])
            paths.append([[(float(x), float(y)) for y, x in c] + [(float(p[1]), float(p[0]))], None, None])
    return paths


def length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def clean(paths, stroke):
    """drop skeleton spurs, then join pieces that meet two at a time"""
    while True:
        deg = {}
        for _, a, b in paths:
            for k in (a, b):
                if k is not None:
                    deg[k] = deg.get(k, 0) + 1
        spurs = [i for i, (p, a, b) in enumerate(paths) if a is not None and b is not None
                 and a != b and {deg[a] == 1, deg[b] == 1} == {True, False}
                 and max(deg[a], deg[b]) > 2 and length(p) < 1.3 * stroke]
        if spurs:
            paths.pop(min(spurs, key=lambda i: length(paths[i][0])))
        else:
            pair = None
            for k, n in deg.items():
                at = [i for i, (_, a, b) in enumerate(paths) if k in (a, b)]
                if n == 2 and len(at) == 2:
                    pair = (k, *at)
                    break
            if not pair:
                break
            k, i, j = pair
            p, a, b = paths[i]
            q, c, d = paths[j]
            if a == k:
                p, a, b = p[::-1], b, a
            if d == k:
                q, c, d = q[::-1], d, c
            paths[i] = [p + q[1:], a, d]
            paths.pop(j)
    return [p for p in paths if length(p[0]) > stroke * 0.5]


# ---------------------------------------------------------------- strokes -> smooth Beziers
def resample(pts, step):
    p = np.array(pts, float)
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    n = max(2, int(math.ceil(d[-1] / step)) + 1)
    t = np.linspace(0, d[-1], n)
    return np.c_[np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])]


def smooth(p, closed, sigma=2.0):
    r = 6
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    if len(p) < 5:
        return p
    r_ = min(r, len(p) - 1)
    k = k[r - r_:r + r_ + 1]
    k /= k.sum()
    if closed:
        ext = np.vstack([p[-r_ - 1:-1], p, p[1:r_ + 1]])
    else:                                                      # point reflection keeps the ends put
        ext = np.vstack([2 * p[0] - p[r_:0:-1], p, 2 * p[-1] - p[-2:-r_ - 2:-1]])
    return np.c_[np.convolve(ext[:, 0], k, "valid"), np.convolve(ext[:, 1], k, "valid")]


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n else v


def fit_cubic(p, t1, t2, tol):
    """Schneider-style least squares fit; splits at the worst point until within tol"""
    chord = np.linalg.norm(p[-1] - p[0])
    if len(p) < 4:
        h = chord / 3
        return [(p[0], p[0] + t1 * h, p[-1] + t2 * h, p[-1])]
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    u = d / d[-1]
    B = np.c_[(1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u ** 2 * (1 - u), u ** 3]
    A1, A2 = np.outer(B[:, 1], t1), np.outer(B[:, 2], t2)
    rest = p - np.outer(B[:, 0] + B[:, 1], p[0]) - np.outer(B[:, 2] + B[:, 3], p[-1])
    M = np.array([[(A1 * A1).sum(), (A1 * A2).sum()], [(A1 * A2).sum(), (A2 * A2).sum()]])
    v = np.array([(A1 * rest).sum(), (A2 * rest).sum()])
    a1, a2 = np.linalg.solve(M, v) if abs(np.linalg.det(M)) > 1e-9 else (chord / 3, chord / 3)
    if not (0 < a1 < d[-1] and 0 < a2 < d[-1]):
        a1 = a2 = chord / 3
    ctrl = (p[0], p[0] + t1 * a1, p[-1] + t2 * a2, p[-1])
    err = np.linalg.norm(B @ np.array(ctrl) - p, axis=1)
    i = int(err.argmax())
    if err[i] <= tol or len(p) < 8:
        return [ctrl]
    i = min(max(i, 3), len(p) - 4)
    tc = unit(p[i - 2] - p[i + 2])
    return fit_cubic(p[:i + 1], t1, tc, tol) + fit_cubic(p[i:], -tc, t2, tol)


def corners(p, w):
    """indices where the direction turns by more than 50 degrees within a short window"""
    turn = np.zeros(len(p))
    for i in range(w, len(p) - w):
        a, b = unit(p[i] - p[i - w]), unit(p[i + w] - p[i])
        turn[i] = math.degrees(math.acos(max(-1, min(1, float(a @ b)))))
    out = []
    for i in np.argsort(-turn):
        if turn[i] < 50:
            break
        if all(abs(i - j) > 2 * w for j in out):
            out.append(int(i))
    return sorted(out)


def to_path(p, closed, stroke):
    """pixel polyline (already resampled every 2 px) -> path data"""
    w = max(3, int(stroke / 4))
    if closed:
        ring = p[:-1]
        c = corners(np.vstack([ring[-w:], ring, ring[:w]]), w)
        start = (c[0] - w) % len(ring) if c else 0
        ring = np.roll(ring, -start, 0)
        p = np.vstack([ring, ring[:1]])
    cuts = [0] + [i for i in corners(p, w) if 2 < i < len(p) - 3] + [len(p) - 1]
    smooth_loop = closed and len(cuts) == 2 and not corners(np.vstack([p[-w - 1:-1], p[:w + 1]]), w)
    out = f"M{geom.f(p[0][0])} {geom.f(p[0][1])}"
    for a, b in zip(cuts, cuts[1:]):
        s = smooth(p[a:b + 1], smooth_loop)
        k = min(4, len(s) - 1)
        t1, t2 = unit(s[k] - s[0]), unit(s[-1 - k] - s[-1])
        if smooth_loop:
            t1 = unit(s[k] - s[-1 - k])
            t2 = -t1
        chord = s[-1] - s[0]
        n = np.linalg.norm(chord)
        if n > 1 and np.abs((s - s[0]) @ (np.array([-chord[1], chord[0]]) / n)).max() < 2.5:
            out += f"L{geom.f(s[-1][0])} {geom.f(s[-1][1])}"
            continue
        for c in fit_cubic(s, t1, t2, 2.5):
            out += "C" + " ".join(geom.f(v) for pt in c[1:] for v in pt)
    return out + ("Z" if closed else "")


# ---------------------------------------------------------------- main
def trace(image, name, out_dir, threshold=128, size=208):
    gray, ink = load_ink(image, threshold)
    dist = cv2.distanceTransform(ink.astype(np.uint8), cv2.DIST_L2, 5)
    skel = thin(ink)
    stroke = 2 * float(np.median(dist[skel]))

    dots, lines_ink = [], ink.copy()                           # isolated small solid blobs are dots
    n, lab, st, cen = cv2.connectedComponentsWithStats(ink.astype(np.uint8), connectivity=8)
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < stroke * stroke * 0.15:
            lines_ink[lab == i] = False                        # speck
        elif max(w, h) < 3.5 * stroke and area / (w * h) > 0.6:
            dots.append(tuple(cen[i]))
            lines_ink[lab == i] = False
    thick = (dist > stroke * 1.25) & lines_ink
    if thick.sum() > stroke * stroke * 0.5:
        print("  warning: large solid black area or very uneven stroke; it traces as a line, check the overlay")
    paths = clean(graph_paths(skel & lines_ink), stroke)
    if not paths and not dots:
        raise SystemExit("nothing to trace")

    pix = [resample(p, 2) for p, a, b in paths]
    closed = [(a is None or a == b) and len(p) > 8 for (_, a, b), p in zip(paths, pix)]
    pts = np.vstack(pix + ([np.array(dots)] if dots else []))
    lo, hi = pts.min(0), pts.max(0)
    s = size / max(hi - lo)
    off = 128 - s * (lo + hi) / 2
    move = lambda d: geom.tr(d, s, float(off[0]), float(off[1]))
    strokes = [move(to_path(p, c, stroke)) for p, c in zip(pix, closed)]
    dots256 = [[round(float(x * s + off[0]), 1), round(float(y * s + off[1]), 1)] for x, y in dots]

    # plate = everything the centrelines enclose; it decides what fill and duotone do
    R = geom.Raster(4)
    wall = R.strokes(geom.parse("".join(strokes)), 1.5)
    _, regions = cv2.connectedComponents((~wall).astype(np.uint8), connectivity=4)
    body = (regions != regions[0, 0]) | wall
    body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21))) > 0
    spec = {"name": name, "body": "", "lines": "".join(strokes), "dots": dots256}
    if body.sum() > 16 * 900:                                  # more than ~900 square units enclosed
        plate = R.trace(body, 0.25)
        core = R.shrink(body, 5)
        cuts, add = "", ""
        for d in strokes:
            sample = np.array([q for sub, _ in geom.flatten(geom.parse(d), 2) for q in sub])
            ij = np.clip((sample * 4).astype(int), 0, R.n - 1)
            if core[ij[:, 1], ij[:, 0]].mean() > 0.4:
                cuts += d
            elif not body[ij[:, 1], ij[:, 0]].mean() > 0.6:
                add += d
        inside = [p for p in dots256 if body[int(p[1] * 4), int(p[0] * 4)]]
        spec["dots"] = [p for p in dots256 if p not in inside]
        spec["cutDots"], spec["cutR"], spec["tint"] = inside, 12, plate
        spec["knock"] = {"plate": plate, "grow": 8, "cuts": cuts, "cutWidth": 10, "add": add, "addWidth": 16}
        if not inside:
            del spec["cutDots"]
    else:
        print("  no enclosed body: fill becomes a plate with the glyph cut out (check for gaps if unexpected)")

    close = 0                                                  # strokes too near each other for bold
    samp = [np.array([q for sub, _ in geom.flatten(geom.parse(d), 4) for q in sub]) for d in strokes]
    for i in range(len(samp)):
        for j in range(i + 1, len(samp)):
            d = np.linalg.norm(samp[i][:, None] - samp[j][None], axis=2)
            if 12 < d.min() < 32:                              # under 12 = they are joined
                close += 1
    if close:
        print(f"  warning: {close} pair(s) of strokes closer than 32 centre to centre; look at bold")

    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps(spec, indent=1), encoding="utf-8")

    seen = np.zeros(ink.shape, np.uint8)                       # overlay + how faithful the trace is
    view = cv2.cvtColor(np.where(ink, 170, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)
    for d in strokes:
        for sub, _ in geom.flatten(geom.parse(d), 0.5):
            a = np.round((np.array(sub) - off) / s).astype(np.int32)
            cv2.polylines(view, [a], False, (0, 0, 220), 3, cv2.LINE_AA)
            cv2.polylines(seen, [a], False, 1, max(1, round(stroke)))
    for x, y in dots:
        cv2.circle(view, (int(x), int(y)), 6, (0, 0, 220), -1)
        cv2.circle(seen, (int(x), int(y)), int(stroke * 1.5), 1, -1)
    cv2.imencode(".png", view)[1].tofile(str(out / f"{name}-trace.png"))
    k = np.ones((7, 7), np.uint8)
    covered = (ink & (cv2.dilate(seen, k) > 0)).sum() / ink.sum()
    true = ((seen > 0) & (cv2.dilate(ink.astype(np.uint8), k) > 0)).sum() / max(1, seen.sum())
    print(f"  {name}: {len(strokes)} strokes, {len(dots)} dots; covers {covered:.0%} of the source ink, "
          f"{true:.0%} of the trace is on ink")
    if min(covered, true) < 0.9:
        print("  warning: below 90%: open the overlay and fix the spec before building")
    return spec


def main(a):
    opt = {"--threshold": 128, "--size": 208}
    for k in opt:
        if k in a:
            i = a.index(k)
            opt[k] = float(a[i + 1])
            a = a[:i] + a[i + 2:]
    if len(a) != 3:
        sys.exit(__doc__)
    trace(a[0], a[1], a[2], opt["--threshold"], opt["--size"])


if __name__ == "__main__":
    main(sys.argv[1:])
