"""combo.py - base icon + corner badges -> a whole icon family, six weights each.

    python3 combo.py combo.json out/

combo.json
{
  "base":   "bomb",                       library/NAME.json, examples/*/NAME.json, or a path (relative to combo.json)
  "prefix": "bomb-",                      output names = prefix + suffix
  "plain":  "plain",                      optional: also build the base alone (centred) as prefix+plain
  "badges": ["add", "remove", "lock"]     glyph names or aliases (library/glyphs/index.json)  ... or
           {"secure": "lock", "error": "exclamation"}      suffix -> glyph
           or "all"
  "layout": {                             every key optional
      "corner": "br",                     br | bl | tr | tl   corner that holds the badge
      "disc": 46,                         badge disc radius (fill disc; keeps outline glyphs inside)
      "scale": null, "offset": null,      force the base placement instead of auto-fit ([dx, dy])
      "clear": 16,                        min clear gap base <-> badge disc at regular (bold gets clear-6)
      "margin": 8                         outer edge never closer than this to the canvas edge (bold)
  }
}

What auto-fit does: anchor the badge disc in its corner (outer edge at 256-margin), anchor the base in
the opposite corner, and take the largest scale (1.00, 0.95, ... 0.50) at which the base ink (regular and
bold) keeps the clearance to the badge disc.  Stroke widths never scale, only the base's geometry.
"""
import copy, json, math, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
import geom, build_icons, make
from geom import parse, xf, to_d, tr

ROOT = HERE.parent
LIB = ROOT / "library"
PATH_KEYS = ["body", "lines", "tint", "fill", "edge", "fillLines"]
PT_KEYS = ["dots", "cutDots", "fillDots"]


# ---------------------------------------------------------------- loading
def load_base(ref, rel=None):
    cands = []
    if rel: cands.append(pathlib.Path(rel) / ref)
    cands += [pathlib.Path(ref), LIB / f"{ref}.json"] + sorted(ROOT.glob(f"examples/*/{ref}.json"))
    for c in cands:
        if c.is_file():
            return json.loads(c.read_text(encoding="utf-8")), c
        if c.with_suffix(".json").is_file():
            return json.loads(c.with_suffix(".json").read_text(encoding="utf-8")), c.with_suffix(".json")
    raise SystemExit(f"base {ref!r} not found (looked in library/, examples/, and next to the combo file)")


def glyph_index():
    return json.loads((LIB / "glyphs" / "index.json").read_text())


def load_glyph(name):
    idx = glyph_index()
    key = idx["aliases"].get(name, name)
    p = LIB / "glyphs" / f"{key}.json"
    if not p.is_file():
        raise SystemExit(f"no glyph {name!r}. available: {', '.join(idx['glyphs'])}; aliases: {', '.join(sorted(idx['aliases']))}")
    return json.loads(p.read_text())


# ---------------------------------------------------------------- spec transforms
def xform_spec(spec, s=1.0, dx=0.0, dy=0.0):
    """scale all geometry by s about (0,0), then shift.  Stroke widths and dot radii do not change."""
    out = copy.deepcopy(spec)
    P_ = lambda d: tr(d, s, dx, dy) if d else d
    Q_ = lambda pts: [[x * s + dx, y * s + dy] + list(rest) for x, y, *rest in pts]
    for k in PATH_KEYS:
        if out.get(k): out[k] = P_(out[k])
    for k in PT_KEYS:
        if k in out: out[k] = Q_(out[k])
    if "bold" in out:
        b = out["bold"]
        for k in ("body", "lines"):
            if b.get(k): b[k] = P_(b[k])
        for k in ("dots", "cutDots"):
            if k in b: b[k] = Q_(b[k])
    return out


def weight_data(spec, bold):
    return {**spec, **spec.get("bold", {})} if bold else spec


def ink(spec, R, bold):
    """raster of the outline ink of a spec at regular (16) or bold (24)"""
    d = weight_data(spec, bold)
    w, dr = (20, 14) if bold else (16, 12)
    m = R.strokes(parse((d.get("body") or "") + (d.get("lines") or "")), w)
    for x, y, *_ in (d.get("dots") or []) + (d.get("cutDots") or []):
        m |= R.disc(x, y, dr)
    return m


def base_fill_mask(base, s, dx, dy, R):
    """fill silhouette of the (transformed) base as a mask"""
    if "knock" in base:
        return geom.knock(base["knock"], R, s, dx, dy)
    return R.polys(parse(tr(base["fill"], s, dx, dy)))


# ---------------------------------------------------------------- layout
CORNERS = {"br": (1, 1), "bl": (-1, 1), "tr": (1, -1), "tl": (-1, -1)}


def badge_centre(corner, disc, margin=8):
    sx, sy = CORNERS[corner]
    return (128 + sx * (128 - margin - disc), 128 + sy * (128 - margin - disc))


class FitError(Exception):
    pass


def fit(base, corner, disc, clear=16, margin=8, forced=None, verbose=True):
    """-> (scale, dx, dy)"""
    if forced and forced.get("scale") is not None:
        return forced["scale"], *forced.get("offset", [0, 0])
    R = geom.Raster(4)
    B = badge_centre(corner, disc, margin)
    ball = R.disc(*B, disc)
    sx, sy = CORNERS[corner]
    for s in [round(1.0 - 0.05 * i, 2) for i in range(11)]:
        t = xform_spec(base, s)
        bb = R.bbox(ink(t, R, True))
        dx = (margin - bb[0]) if sx > 0 else (256 - margin - bb[2])      # anchor in the corner opposite the badge
        dy = (margin - bb[1]) if sy > 0 else (256 - margin - bb[3])
        dx, dy = round(dx), round(dy)
        t = xform_spec(base, s, dx, dy)
        mb, mr = ink(t, R, True), ink(t, R, False)
        b2 = R.bbox(mb)
        if b2[0] < margin - .5 or b2[1] < margin - .5 or b2[2] > 256 - margin + .5 or b2[3] > 256 - margin + .5:
            continue
        if R.dist_between(mr, ball) >= clear and R.dist_between(mb, ball) >= clear - 6:
            if verbose: print(f"  fit: base scale {s}, offset ({dx}, {dy}), badge centre {tuple(round(v) for v in B)}")
            return s, dx, dy
    raise FitError("base cannot be fitted next to the badge at scale >= 0.5")


def centre_plain(base):
    R = geom.Raster(4)
    bb = R.bbox(ink(base, R, False))
    dx, dy = round(128 - (bb[0] + bb[2]) / 2), round(128 - (bb[1] + bb[3]) / 2)
    bbb = R.bbox(ink(xform_spec(base, 1, dx, dy), R, True))
    if bbb[0] < 7.5 or bbb[1] < 7.5 or bbb[2] > 248.5 or bbb[3] > 248.5:
        print("  warning: base alone does not fit the 8..248 box at bold when centred")
    return dx, dy


# ---------------------------------------------------------------- assembling
def glyph_fill_mask(g, B, disc, R):
    if g["kind"] == "sign":
        m = R.disc(*B, disc)
        fl = g.get("fill", {})
        sc, w = fl.get("cutScale", 0.7), fl.get("cutWidth", 12)
        m &= ~R.strokes(xf(parse(g["lines"]), sc, B[0], B[1]), w)
        for x, y, r in fl.get("cutDots", []):
            m &= ~R.disc(B[0] + x, B[1] + y, r)
        return m
    return geom.knock(g["fill"]["knock"], R, 1, B[0], B[1])


def shift_pts(pts, B):
    return [[x + B[0], y + B[1]] for x, y in pts]


def add_badge(base_t, base_fill_d, g, B, name):
    sp = copy.deepcopy(base_t)
    sp["name"] = name
    sp.setdefault("body", "")
    gl = tr(g["lines"], 1, *B)
    sp["lines"] = (base_t.get("lines") or "") + gl
    sp["dots"] = (base_t.get("dots") or []) + shift_pts(g.get("dots", []), B)
    tint = base_t.get("tint", base_t.get("body", ""))
    sp["tint"] = (tint or "") + (tr(g["tint"], 1, *B) if g.get("tint") else "")
    if "bold" in g or "bold" in base_t:
        bb, gb = base_t.get("bold", {}), g.get("bold", {})
        sp["bold"] = {
            "body": bb.get("body", base_t.get("body", "")),
            "lines": bb.get("lines", base_t.get("lines", "")) + tr(gb.get("lines", g["lines"]), 1, *B),
            "dots": bb.get("dots", base_t.get("dots", [])) + shift_pts(gb.get("dots", g.get("dots", [])), B),
        }
        if "cutDots" in bb or "cutDots" in base_t:
            sp["bold"]["cutDots"] = bb.get("cutDots", base_t.get("cutDots", []))
    sp["fillDots"] = base_t.get("fillDots", base_t.get("dots", []))        # glyph dots are cut/solid in the fill path
    sp.pop("knock", None)
    return sp


def build(combo_path, out_dir, report=True):
    cp = pathlib.Path(combo_path)
    combo = json.loads(cp.read_text(encoding="utf-8"))
    base, bpath = load_base(combo["base"], cp.parent)
    lay = combo.get("layout", {})
    plate = make.is_open(base)
    if plate and "fill" not in base:          # outline ink stands in for the base while fitting the badge
        base["knock"] = {"plate": "", "add": (base.get("body") or "") + base.get("lines", ""), "addWidth": 16}
    corner, disc = lay.get("corner", "br"), lay.get("disc", 46)
    clear, margin = lay.get("clear", 16), lay.get("margin", 8)
    prefix = combo.get("prefix", f"{base.get('name', cp.stem)}-")
    print(f"base {bpath.name}  corner {corner}  disc {disc}")

    badges = combo.get("badges", [])
    if badges == "all":
        badges = glyph_index()["glyphs"]
    if isinstance(badges, list):
        badges = {b: b for b in badges}

    Rf = geom.fine()
    forced = {"scale": lay["scale"], "offset": lay.get("offset", [0, 0])} if lay.get("scale") else None
    mode, halo_gap = lay.get("mode", "auto"), lay.get("halo", 8)
    B = badge_centre(corner, disc, margin)
    if mode != "halo":
        try:
            s, dx, dy = fit(base, corner, disc, clear, margin, forced)
            mode = "fit"
        except FitError as e:
            if mode == "fit":
                raise SystemExit(f"{e}: give layout.scale/offset, a smaller layout.disc, another corner, or mode halo")
            print(f"  {e} -> halo mode (the badge overlaps the base, which is cut away around it)")
            mode = "halo"
    if mode == "halo":
        s = 1.0
        dx, dy = centre_plain(base)
        print(f"  halo: base centred, offset ({dx}, {dy}), cut radius {disc + halo_gap}, badge centre {tuple(round(v) for v in B)}")
    base_t = xform_spec(base, s, dx, dy)
    if "knock" in base:
        bmask = geom.knock(base["knock"], Rf, s, dx, dy)
    else:
        bmask = Rf.polys(parse(tr(base["fill"], s, dx, dy)))
    halo = None
    if mode == "halo":
        halo = Rf.disc(*B, disc + halo_gap)
        for x, y, *_ in base_t.get("cutDots", []):
            bmask &= ~Rf.disc(x, y, base.get("cutR", 12))
        bmask &= ~halo
        solids = {}
        for wname, w, dr, bold in (("thin", 8, 8, False), ("light", 12, 10, False), ("regular", 16, 12, False), ("bold", 20, 14, True)):
            d_ = weight_data(base_t, bold)
            m = Rf.strokes(parse((d_.get("body") or "") + (d_.get("lines") or "")), w)
            for x, y, *_ in (d_.get("dots") or []) + (d_.get("cutDots") or []):
                m |= Rf.disc(x, y, dr)
            solids[wname] = Rf.trace(m & ~halo, 0.04)
        tsrc = base_t.get("tint", base_t.get("body", ""))
        halo_tint = Rf.trace(Rf.polys(parse(tsrc)) & ~halo) if tsrc else ""
        for k in ("body", "lines", "dots", "cutDots", "fillDots", "tint", "bold"):
            base_t.pop(k, None)
        base_t.update(body="", lines="", dots=[], cutDots=[], fillDots=[], solid=solids, tint=halo_tint)
    base_fill_d = Rf.trace(bmask)
    base_t["fill"] = base_fill_d
    base_dt = None

    written = []
    out = pathlib.Path(out_dir)
    if combo.get("plain"):
        pdx, pdy = centre_plain(base)
        pt = xform_spec(base, 1, pdx, pdy)
        pt["name"] = prefix + combo["plain"]
        pt["fill"] = Rf.trace(geom.knock(base["knock"], Rf, 1, pdx, pdy)) if "knock" in base else pt["fill"]
        pt.pop("knock", None)
        if plate:
            pt["fill"] = make.plate_fill(pt); pt.pop("body", None); pt["fillDots"] = []
        build_icons.write_icon(pt, out, preview=False); written.append(pt["name"])
        print(f"  {pt['name']:28s} (base alone, centred)")

    import cv2
    for suffix, gname in badges.items():
        g = load_glyph(gname)
        name = prefix + suffix
        gmask = glyph_fill_mask(g, B, disc, Rf)
        if base_dt is None:
            base_dt = cv2.distanceTransform(np.where(bmask, 0, 255).astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        gap = float(base_dt[gmask].min()) / Rf.res if gmask.any() else 99
        if gap < 8:
            print(f"  WARNING {name}: fill of badge is only {gap:.1f} from the base fill (want >= 12)")
        sp = add_badge(base_t, base_fill_d, g, B, name)
        sp["fill"] = base_fill_d + Rf.trace(gmask)
        if plate:
            sp["fill"] = make.plate_fill(sp); sp.pop("body", None); sp["fillDots"] = []
        build_icons.write_icon(sp, out, preview=False)
        written.append(name)
        print(f"  {name:28s} glyph {g['name']:12s} fill gap {gap:5.1f}")
    return written


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
