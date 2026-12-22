"""Orthographic views of a small 3D part list, resolved into DXF linework (visible, hidden, cut) with hatches and real dimensions.

A part is a prism: a polygon in the plane of two axes, extruded along the third. A view looks along one axis, optionally from a cut
plane. Nearer parts hide farther ones. Everything is drawn 1:1 in centimetres; `s` is the plot scale (25 for 1:25) and only sizes
the annotations, the dashes and the hatches.
"""
import math

import ezdxf
import numpy as np
from ezdxf.enums import TextEntityAlignment as TA
from shapely.geometry import LineString, Point, box as sbox
from shapely.ops import linemerge, transform as stransform

EPS = 1e-6
BIG = 1e5


def R(x0, y0, x1, y1):
    return sbox(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))


def polys_of(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type == "Polygon":
        return [g]
    if g.geom_type in ("MultiPolygon", "GeometryCollection"):
        return [q for part in g.geoms for q in polys_of(part)]
    return []


def lines_of(g):
    if g is None or g.is_empty:
        return []
    if g.geom_type in ("LineString", "LinearRing"):
        return [g] if g.length > EPS else []
    if g.geom_type == "MultiLineString":
        m = linemerge(g)
        return [m] if m.geom_type == "LineString" else [q for q in m.geoms if q.length > EPS]
    if g.geom_type == "GeometryCollection":
        return [q for part in g.geoms for q in lines_of(part)]
    return []


class Part:
    def __init__(self, name, grp, axis, poly, a, b, mat=None, circ=None, rr=None, only=None, lay=None):
        self.name, self.grp, self.axis, self.poly = name, grp, axis, poly
        self.a, self.b = min(a, b), max(a, b)
        self.mat, self.circ, self.rr, self.only, self.lay = mat, circ, rr, only, lay
        self.ghost = False


def box3(name, grp, x0, x1, y0, y1, z0, z1, **kw):
    return Part(name, grp, "z", R(x0, y0, x1, y1), z0, z1, **kw)


def cyl(name, grp, axis, c, r, a, b, **kw):
    return Part(name, grp, axis, Point(c).buffer(r, 24), a, b, circ=(c[0], c[1], r), **kw)


class View:
    """d: viewing direction, h and v: the model axes shown to the right and upward, e.g. View("+y", "+x", "+z")."""

    def __init__(self, d, h, v, cut=None, win=None, skip=(), hidden=()):
        self.dname = d
        self.dsg, self.dax = (1 if d[0] == "+" else -1), d[1]
        self.hsg, self.hax = (1 if h[0] == "+" else -1), h[1]
        self.vsg, self.vax = (1 if v[0] == "+" else -1), v[1]
        self.cut, self.win, self.skip, self.hidden = cut, win, set(skip), set(hidden)

    def H(self, *vals):
        return sorted(self.hsg * q for q in vals)

    def Vv(self, *vals):
        return sorted(self.vsg * q for q in vals)

    def pt(self, x=0.0, y=0.0, z=0.0):
        c = {"x": x, "y": y, "z": z}
        return (self.hsg * c[self.hax], self.vsg * c[self.vax])


def project(p, V):
    oth = [c for c in "xyz" if c != p.axis]
    tc = None if V.cut is None else V.dsg * V.cut
    out = []
    if V.dax == p.axis:
        lo, hi = sorted((V.dsg * p.a, V.dsg * p.b))
        if tc is not None and hi <= tc + EPS:
            return out
        ih, iv = oth.index(V.hax), oth.index(V.vax)
        def to_screen(x, y, z=None):
            c = (np.asarray(x, dtype=float), np.asarray(y, dtype=float))
            return V.hsg * c[ih], V.vsg * c[iv]

        g = stransform(to_screen, p.poly)
        cut = tc is not None and lo < tc - EPS
        circ = rr = None
        if p.circ:
            circ = (V.hsg * p.circ[ih], V.vsg * p.circ[iv], p.circ[2])
        if p.rr:
            a, b = (p.rr[0], p.rr[1]), (p.rr[2], p.rr[3])
            hs, vs = sorted((V.hsg * a[ih], V.hsg * b[ih])), sorted((V.vsg * a[iv], V.vsg * b[iv]))
            rr = (hs[0], vs[0], hs[1], vs[1], p.rr[4])
        out.append(dict(kind="cut" if cut else "seen", g=g, depth=tc if cut else lo, circ=circ, rr=rr))
        return out
    di = oth.index(V.dax)
    wax = oth[1 - di]

    def rect(w0, w1):
        c0, c1 = {wax: w0, p.axis: p.a}, {wax: w1, p.axis: p.b}
        return R(V.hsg * c0[V.hax], V.vsg * c0[V.vax], V.hsg * c1[V.hax], V.vsg * c1[V.vax])

    beyond = p.poly
    if tc is not None:
        c = V.cut
        lo, hi = (c, BIG) if V.dsg > 0 else (-BIG, c)
        half = sbox(lo, -BIG, hi, BIG) if di == 0 else sbox(-BIG, lo, BIG, hi)
        beyond = p.poly.intersection(half)
        line = LineString([(c, -BIG), (c, BIG)]) if di == 0 else LineString([(-BIG, c), (BIG, c)])
        for seg in lines_of(p.poly.intersection(line)):
            ws = [q[1 - di] for q in seg.coords]
            if max(ws) - min(ws) > EPS:
                out.append(dict(kind="cut", g=rect(min(ws), max(ws)), depth=tc, circ=None, rr=None))
    for piece in polys_of(beyond):
        if piece.area < 1e-9:
            continue
        b = piece.bounds
        w0, w1 = (b[1], b[3]) if di == 0 else (b[0], b[2])
        d0, d1 = (b[0], b[2]) if di == 0 else (b[1], b[3])
        out.append(dict(kind="seen", g=rect(w0, w1), depth=min(V.dsg * d0, V.dsg * d1), circ=None, rr=None))
    return out


def resolve(parts, V):
    items = []
    for p in parts:
        if p.name in V.skip or p.grp in V.skip or (p.only and V.dname not in p.only):
            continue
        for it in project(p, V):
            it["p"] = p
            items.append(it)
    items.sort(key=lambda it: (round(it["depth"], 5), it["kind"] != "cut"))
    cover, res = None, []
    for it in items:
        p, g = it["p"], it["g"]
        b = g.boundary
        if p.ghost:
            res.append((it, b, None, False))
            continue
        vis, hid, full = b, None, True
        if cover is not None and b.intersects(cover):
            vis = b.difference(cover)
            full = vis.length > b.length - 1e-6
            if not full and (p.name in V.hidden or p.grp in V.hidden):
                hid = b.intersection(cover.buffer(-1e-5))
        res.append((it, vis, hid, full))
        cover = g if cover is None else cover.union(g)
    return res


LAYERS = [  # name, ACI colour, linetype, lineweight (1/100 mm)
    ("F-OUTLINE", 7, "CONTINUOUS", 35), ("F-CUT", 7, "CONTINUOUS", 50), ("F-CUT-HATCH", 8, "CONTINUOUS", 9),
    ("F-HIDDEN", 8, "DASHED", 18), ("F-CLOSED-STATE", 6, "DASHED", 18), ("F-BEAM", 30, "DASHDOT", 13),
    ("F-SCREEN-IMAGE", 4, "CONTINUOUS", 18), ("F-BUILDING", 8, "CONTINUOUS", 25), ("F-BUILDING-HATCH", 9, "CONTINUOUS", 9),
    ("F-CONTEXT", 9, "CONTINUOUS", 18), ("F-CONTEXT-HATCH", 9, "CONTINUOUS", 9), ("F-BREAK", 8, "CONTINUOUS", 13),
    ("F-CENTER", 1, "CENTER", 13), ("F-SECTION-MARK", 1, "DASHDOT", 50), ("F-DIMS", 5, "CONTINUOUS", 13),
    ("F-TEXT", 7, "CONTINUOUS", 18), ("F-TITLES", 7, "CONTINUOUS", 25), ("F-FRAME", 7, "CONTINUOUS", 50),
    ("F-PAPER-EDGE", 9, "CONTINUOUS", 9), ("F-VIEWPORT", 9, "CONTINUOUS", 9),
]
MAT = {  # material: hatch layer, pattern (None = solid), RGB of a solid fill
    "concrete": ("F-BUILDING-HATCH", "ANSI31", None), "gypsum": ("F-BUILDING-HATCH", None, (226, 226, 226)),
    "solid": ("F-CUT-HATCH", None, (64, 64, 64)), "device": ("F-CUT-HATCH", "ANSI37", None), "ctx": ("F-CONTEXT-HATCH", None, (224, 224, 224)),
}
LAY = {("bld", "cut"): "F-BUILDING", ("bld", "seen"): "F-BUILDING", ("ctx", "cut"): "F-CONTEXT", ("ctx", "seen"): "F-CONTEXT",
       ("proj", "cut"): "F-CUT", ("proj", "seen"): "F-OUTLINE", ("scr", "cut"): "F-CUT", ("scr", "seen"): "F-OUTLINE"}
AL = {"mc": TA.MIDDLE_CENTER, "ml": TA.MIDDLE_LEFT, "mr": TA.MIDDLE_RIGHT, "bc": TA.BOTTOM_CENTER, "tc": TA.TOP_CENTER,
      "bl": TA.BOTTOM_LEFT, "br": TA.BOTTOM_RIGHT, "tl": TA.TOP_LEFT, "tr": TA.TOP_RIGHT}
SCALES = (25, 5, 2)


def new_doc():
    doc = ezdxf.new("R2010", setup=True)
    h = doc.header
    h["$INSUNITS"], h["$MEASUREMENT"], h["$LUNITS"], h["$LUPREC"] = 5, 1, 2, 1
    h["$LTSCALE"], h["$PSLTSCALE"] = 1.0, 0
    doc.styles.add("HEB", font="arial.ttf")
    doc.styles.add("HEB-BOLD", font="arialbd.ttf")
    for name, aci, lt, lw in LAYERS:
        doc.layers.add(name, color=aci, linetype=lt, lineweight=lw)
    doc.layers.get("F-VIEWPORT").dxf.plot = 0
    for s in SCALES:  # sizes are paper centimetres; DIMSCALE carries the plot scale
        doc.dimstyles.new("F-DIM-%d" % s, dxfattribs=dict(
            dimtxsty="HEB", dimtxt=0.25, dimasz=0.16, dimexe=0.12, dimexo=0.1, dimgap=0.06, dimtad=1, dimtih=0, dimtoh=0, dimscale=float(s),
            dimblk="OBLIQUE", dimtsz=0.0, dimdec=1, dimzin=8, dimlfac=1.0, dimclrd=5, dimclre=5, dimclrt=5, dimdsep=ord(".")))
    return doc


def fmt(v):
    """A length as the dimension style prints it: one decimal, no trailing zeros."""
    t = "%.1f" % v
    return t[:-2] if t.endswith(".0") else t


class Dw:
    """Draws into a layout at an origin; all points are local centimetres."""

    def __init__(self, msp, ox, oy, s):
        self.msp, self.ox, self.oy, self.s = msp, ox, oy, s
        self.ds = "F-DIM-%d" % s

    def at(self, dx, dy, s=None):
        return Dw(self.msp, self.ox + dx, self.oy + dy, s or self.s)

    def P(self, p):
        return (self.ox + p[0], self.oy + p[1])

    def att(self, layer, lt=None):
        a = {"layer": layer, "ltscale": 0.55 * self.s}
        if lt:
            a["linetype"] = lt
        return a

    def pline(self, pts, layer, closed=False, lt=None):
        pts = [self.P(p) for p in pts]
        if len(pts) == 2 and not closed:
            self.msp.add_line(pts[0], pts[1], dxfattribs=self.att(layer, lt))
        elif len(pts) >= 2:
            self.msp.add_lwpolyline(pts, close=closed, dxfattribs=self.att(layer, lt))

    def geom(self, g, layer, lt=None):
        for ls in lines_of(g):
            cs = list(ls.simplify(0).coords)
            closed = len(cs) > 3 and math.dist(cs[0], cs[-1]) < 1e-9
            self.pline(cs[:-1] if closed else cs, layer, closed, lt)

    def circle(self, c, r, layer, lt=None):
        self.msp.add_circle(self.P(c), r, dxfattribs=self.att(layer, lt))

    def rrect(self, h0, v0, h1, v1, r, layer):
        k = math.tan(math.pi / 8)
        pts = [(h0 + r, v0, 0), (h1 - r, v0, k), (h1, v0 + r, 0), (h1, v1 - r, k), (h1 - r, v1, 0), (h0 + r, v1, k), (h0, v1 - r, 0), (h0, v0 + r, k)]
        self.msp.add_lwpolyline([(self.ox + x, self.oy + y, b) for x, y, b in pts], format="xyb", close=True, dxfattribs=self.att(layer))

    def hatch(self, g, mat, circ=None):
        lay, pat, rgb = MAT[mat]
        for p in polys_of(g):
            if p.area < 1e-6:
                continue
            h = self.msp.add_hatch(color=256, dxfattribs={"layer": lay})
            if pat:
                h.set_pattern_fill(pat, scale=0.08 * self.s)
            else:
                h.rgb = rgb
            if circ:
                c, r = self.P(circ[:2]), circ[2]
                h.paths.add_polyline_path([(c[0] - r, c[1], 1), (c[0] + r, c[1], 1)], is_closed=True, flags=ezdxf.const.BOUNDARY_PATH_EXTERNAL)
                continue
            h.paths.add_polyline_path([self.P(q) for q in p.exterior.coords[:-1]], is_closed=True, flags=ezdxf.const.BOUNDARY_PATH_EXTERNAL)
            for ring in p.interiors:
                h.paths.add_polyline_path([self.P(q) for q in ring.coords[:-1]], is_closed=True, flags=ezdxf.const.BOUNDARY_PATH_DEFAULT)

    def text(self, p, t, h=2.5, al="mc", rot=0.0, bold=False, layer="F-TEXT"):
        e = self.msp.add_text(t, height=h * 0.1 * self.s, dxfattribs={"layer": layer, "style": "HEB-BOLD" if bold else "HEB", "rotation": rot})
        e.set_placement(self.P(p), align=AL[al])

    def dim(self, a, b, at, axis="H", txt="<>", loc=None, ov=None):
        if axis == "H":
            if abs(a[0] - b[0]) < 1e-6:
                return
            base, ang = ((a[0] + b[0]) / 2, at), 0.0
        else:
            if abs(a[1] - b[1]) < 1e-6:
                return
            base, ang = (at, (a[1] + b[1]) / 2), 90.0
        d = self.msp.add_linear_dim(base=self.P(base), p1=self.P(a), p2=self.P(b), angle=ang, text=txt, dimstyle=self.ds, override=ov or {},
                                    location=self.P(loc) if loc else None, dxfattribs={"layer": "F-DIMS"})
        d.render()

    def chain(self, vals, ref, at, axis="H", tpos=None):
        """A run of dimensions between sorted values, measured at `ref` and drawn at `at`.

        A span too short for its number gets the number outside: before the first span, after the last one, and raised
        between its own extension lines for a span in the middle. `tpos` slides the number along the line (to keep clear of another line).
        """
        vals = sorted(vals)
        n = len(vals) - 1
        th = 0.25 * self.s
        out = 1.0 if at >= ref else -1.0
        for i, (a, b) in enumerate(zip(vals, vals[1:])):
            if b - a < 1e-6:
                continue
            w = 0.58 * len(fmt(b - a)) * th
            along = perp = None
            if b - a < w + 0.9 * th:
                if i == 0:
                    along, perp = a - w / 2 - 0.55 * th, 0.0
                elif i == n - 1:
                    along, perp = b + w / 2 + 0.55 * th, 0.0
                else:
                    along, perp = (a + b) / 2, -out * 1.6 * th
            elif tpos is not None and a + w < tpos < b - w:
                along, perp = tpos, 0.75 * th * (1.0 if axis == "H" else -1.0)
            if axis == "H":
                self.dim((a, ref), (b, ref), at, "H", loc=None if along is None else (along, at + perp), ov=None if along is None else {"dimtmove": 2})
            else:
                self.dim((ref, a), (ref, b), at, "V", loc=None if along is None else (at + perp, along), ov=None if along is None else {"dimtmove": 2})

    def note(self, tip, pos, t, sub=None, h=2.5, dot=True):
        s = self.s
        self.pline([tip, pos], "F-TEXT")
        if dot:
            self.circle(tip, 0.035 * s, "F-TEXT")
        right = pos[0] >= tip[0]
        tp = (pos[0] + (0.08 * s if right else -0.08 * s), pos[1])
        self.text(tp, t, h, "ml" if right else "mr")
        if sub:
            self.text((tp[0], tp[1] - 0.36 * s * h / 2.5), sub, h * 0.92, "ml" if right else "mr")

    def center(self, a, b):
        self.pline([a, b], "F-CENTER")

    def beam(self, a, b):
        self.pline([a, b], "F-BEAM")

    def arrow(self, tip, d, size):
        """Solid arrow head with its tip at `tip`, pointing along the unit vector d."""
        n = (-d[1], d[0])
        b = (tip[0] - d[0] * size, tip[1] - d[1] * size)
        p1, p2 = (b[0] + n[0] * size * 0.32, b[1] + n[1] * size * 0.32), (b[0] - n[0] * size * 0.32, b[1] - n[1] * size * 0.32)
        self.msp.add_solid([self.P(tip), self.P(p1), self.P(p2), self.P(p2)], dxfattribs={"layer": "F-SECTION-MARK"})

    def secmark(self, a, b, look, letter):
        """Section line from a to b; `look` is the unit viewing direction. Heavy ends, arrows and the letter at both ends."""
        s = self.s
        L = math.dist(a, b)
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        self.pline([a, b], "F-CENTER")
        for p, sg in ((a, 1), (b, -1)):
            q = (p[0] + u[0] * sg * 0.9 * s, p[1] + u[1] * sg * 0.9 * s)
            self.msp.add_lwpolyline([self.P(p), self.P(q)], dxfattribs={"layer": "F-SECTION-MARK", "linetype": "CONTINUOUS", "const_width": 0.06 * s})
            tip = (p[0] + look[0] * 0.75 * s, p[1] + look[1] * 0.75 * s)
            self.pline([p, tip], "F-SECTION-MARK", lt="CONTINUOUS")
            self.arrow(tip, look, 0.35 * s)
            self.text((p[0] - u[0] * sg * 0.45 * s + look[0] * 0.35 * s, p[1] - u[1] * sg * 0.45 * s + look[1] * 0.35 * s), letter, 4.5, "mc", bold=True, layer="F-TITLES")

    def breakline(self, a, b):
        """Thin break line with one zigzag in the middle."""
        s = self.s
        L = math.dist(a, b)
        if L < 0.5 * s:
            self.pline([a, b], "F-BREAK")
            return
        u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        n = (-u[1], u[0])
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d, w = 0.07 * s, 0.11 * s
        p1 = (m[0] - u[0] * d, m[1] - u[1] * d)
        p2 = (m[0] - u[0] * d / 3 + n[0] * w, m[1] - u[1] * d / 3 + n[1] * w)
        p3 = (m[0] + u[0] * d / 3 - n[0] * w, m[1] + u[1] * d / 3 - n[1] * w)
        p4 = (m[0] + u[0] * d, m[1] + u[1] * d)
        self.pline([a, p1, p2, p3, p4, b], "F-BREAK")


def draw_view(dw, parts, V):
    """Resolve the view and emit hatches, visible, hidden and ghost linework. Returns the resolved list."""
    res = resolve(parts, V)
    win = R(*V.win)
    wb = win.boundary
    for it, vis, hid, full in res:
        p = it["p"]
        if it["kind"] == "cut" and not p.ghost and p.mat:
            inside = win.contains(it["g"])
            dw.hatch(it["g"] if inside else it["g"].intersection(win), "ctx" if p.grp == "ctx" else p.mat, circ=it["circ"] if inside else None)
    for it, vis, hid, full in res:
        p, g = it["p"], it["g"]
        lay = "F-CLOSED-STATE" if p.ghost else (p.lay or LAY[(p.grp, it["kind"])])
        inside = win.contains(g)
        if full and inside and it["circ"]:
            dw.circle(it["circ"][:2], it["circ"][2], lay)
        elif full and inside and it["rr"]:
            dw.rrect(*it["rr"], lay)
        elif full and inside:
            for ring in [g.exterior] + list(g.interiors):
                dw.pline(list(ring.simplify(0).coords)[:-1], lay, closed=True)
        else:
            dw.geom(vis if inside else vis.intersection(win), lay)
        if hid is not None and not hid.is_empty:
            if it["circ"] and inside and hid.length > g.boundary.length - 1e-4:
                dw.circle(it["circ"][:2], it["circ"][2], "F-HIDDEN")
            else:
                dw.geom(hid if inside else hid.intersection(win), "F-HIDDEN")
        if it["kind"] == "cut" and not inside and not p.ghost:
            c = g.intersection(win)
            if not c.is_empty:
                for ls in lines_of(c.boundary.intersection(wb)):
                    cs = list(ls.simplify(0).coords)
                    for a, b in zip(cs, cs[1:]):
                        dw.breakline(a, b)
    return res
