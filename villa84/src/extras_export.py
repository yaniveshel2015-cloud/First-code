"""Everything of the design that the Revit build leaves out, as plain solids for Revit.

The Revit build (revit_export.py + villa84_build.py) makes the shell of native elements: walls, floors, roofs, openings,
stairs, rooms. This file writes the rest of the same design, taken from the 3D model behind the renders, as vertical
prisms and terrain meshes: furniture and fixtures, floor finishes, roof finishes and parapets, glass guards, the site
walls, paving, pool, pergola, utility pillars, the entrance stair, parking bays, cars, trees and the designed ground.
villa84_extras.py turns them into DirectShape elements with materials.

  python extras_export.py model3d.json villa84-revit-extras.json      (model3d.json is written on the way, by geom3d)

Coordinates are design metres, z relative to level 0.00 (+91.00), the same frame as villa84-revit-data.json.
"""
import ast
import collections
import json
import math
import os
import sys

import shapely
from shapely.geometry import Point, Polygon, box as sbox
from shapely.geometry.polygon import orient

import symbols as S
import draw as D
import model as M

HERE = os.path.dirname(os.path.abspath(__file__))
G3D, OUT = sys.argv[1], sys.argv[2]
sys.argv = [sys.argv[0], G3D]
import geom3d as G3  # noqa: E402  builds the 3D model, writes model3d.json, and keeps the ground zones for the terrain below

# ------------------------------------------------------------------ names
KIND = {  # symbol: (Hebrew name, Revit category)
    "chair": ("כיסא", "OST_Furniture"), "armchair": ("כורסה", "OST_Furniture"), "sofa": ("ספה", "OST_Furniture"),
    "chaise": ("שזלונג", "OST_Furniture"), "beanbag": ("פוף", "OST_Furniture"), "bench": ("ספסל", "OST_Furniture"),
    "cinema_seat": ("כיסא קולנוע", "OST_Furniture"), "round_table": ("שולחן עגול", "OST_Furniture"), "table": ("שולחן", "OST_Furniture"),
    "dining": ("שולחן אוכל וכיסאות", "OST_Furniture"), "wardrobe": ("ארון בגדים", "OST_Casework"), "shelf": ("מדפים", "OST_Casework"),
    "console": ("קונסולה", "OST_Furniture"), "tv_unit": ("מזנון טלוויזיה", "OST_Furniture"), "desk": ("שולחן עבודה וכיסא", "OST_Furniture"),
    "rug": ("שטיח", "OST_Furniture"), "plant": ("עציץ", "OST_Planting"), "counter": ("משטח וארונות מטבח", "OST_Casework"),
    "tall_units": ("ארונות גבוהים ומקרר", "OST_Casework"), "island": ("אי מטבח", "OST_Casework"), "bed": ("מיטה", "OST_Furniture"),
    "nightstand": ("שידת לילה", "OST_Furniture"), "wc": ("אסלה", "OST_PlumbingFixtures"), "basin": ("כיור", "OST_PlumbingFixtures"),
    "vanity": ("ארון אמבטיה וכיורים", "OST_PlumbingFixtures"), "shower": ("מקלחון", "OST_PlumbingFixtures"),
    "bathtub": ("אמבטיה", "OST_PlumbingFixtures"), "washer": ("מכונת כביסה ומייבש", "OST_SpecialityEquipment"),
    "treadmill": ("הליכון", "OST_SpecialityEquipment"), "bike": ("אופני כושר", "OST_SpecialityEquipment"),
    "rack": ("מתקן משקולות", "OST_SpecialityEquipment"), "jacuzzi": ("ג׳קוזי", "OST_PlumbingFixtures"),
    "sauna": ("סאונה", "OST_SpecialityEquipment"), "lounger": ("מיטת שיזוף", "OST_Furniture"), "parasol": ("שמשייה", "OST_Furniture"),
    "tank": ("מכל מים", "OST_MechanicalEquipment"), "plotter": ("פלוטר", "OST_SpecialityEquipment"),
}
TAG = {  # tags of solids drawn directly in the plans
    "library": ("ספרייה", "OST_Casework"), "marble wall": ("קיר שיש", "OST_Casework"), "sofa": ("ספה", "OST_Furniture"),
    "sofa back": ("ספה", "OST_Furniture"), "chaise": ("שזלונג", "OST_Furniture"), "table": ("שולחן סלון", "OST_Furniture"),
    "armchair": ("כורסה", "OST_Furniture"),
}
NAMED = {  # named pieces of the 3D model: (Hebrew name, Revit category)
    "boundary wall": ("גדר אבן היקפית", "OST_Walls"), "retaining wall drive": ("קיר תומך, רחבת הכניסה", "OST_Walls"),
    "retaining wall lawn": ("קיר תומך, מדשאה", "OST_Walls"), "retaining wall ecourt": ("קיר תומך, חצר אנגלית", "OST_Walls"),
    "retaining wall npath": ("קיר תומך, שביל צפוני", "OST_Walls"), "retaining wall ocourt": ("קיר תומך, חצר המשרד", "OST_Walls"),
    "pergola": ("פרגולה", "OST_GenericModel"), "entrance stair": ("מדרגות כניסה", "OST_GenericModel"),
    "entrance stair landing": ("משטח מדרגות כניסה", "OST_GenericModel"), "ramp": ("רמפה נגישה למשרד", "OST_Site"),
    "ramp landing": ("משטח ביניים ברמפה", "OST_Site"), "bridge": ("גשר מעל החצר האנגלית", "OST_Site"),
    "foundation": ("יסוד", "OST_StructuralFoundation"), "patio garden": ("גינת הפטיו", "OST_Site"),
    "pool deck": ("דק הבריכה", "OST_Site"), "pool floor": ("רצפת הבריכה", "OST_Site"), "pool shell": ("דפנות הבריכה", "OST_Site"),
    "pool water": ("מי הבריכה", "OST_Site"), "balcony guard": ("מעקה זכוכית, מרפסת", "OST_GenericModel"),
    "terrace guard": ("מעקה זכוכית, מרפסת הגג", "OST_GenericModel"), "patio guard": ("מעקה זכוכית, פטיו", "OST_GenericModel"),
    "stair balustrade": ("מעקה זכוכית, מדרגות", "OST_GenericModel"), "entrance stair guard": ("מעקה זכוכית, מדרגות כניסה", "OST_GenericModel"),
    "stairwell guard": ("מעקה זכוכית, חלל המדרגות", "OST_GenericModel"), "bridge guard": ("מעקה זכוכית, גשר", "OST_GenericModel"),
    "terrace glass strip": ("רצפת זכוכית, חלון גג", "OST_GenericModel"),
}
for p in M.PILLARS:
    NAMED["pillar " + p["id"]] = (p["name"], "OST_GenericModel")
UNNAMED_SITE = {"hedge": ("גדר חיה", "OST_Planting"), "planter": ("אדנית", "OST_GenericModel"), "soil": ("אדמת אדנית", "OST_GenericModel"),
                "concrete": ("משטח בטון", "OST_Site")}
MESH = {"drive": "רחבת כניסה וחניה", "ocourt": "חצר המשרד", "ecourt": "חצר אנגלית", "lawn": "מדשאה", "npath": "שביל צפוני",
        "garden": "גינה", "road": "כביש", "walk": "מדרכה", "around": "קרקע סביב המגרש", "base": "חתך הקרקע"}
FLOOR_NAME = {"B": "מרתף", "G": "קרקע", "F": "קומה א׳", "R": "גג", "S": "פיתוח"}
MAT_NAME = {
    "wall_ext": "טיח לבן, חוץ", "wall_int": "טיח וצבע, פנים", "concrete": "בטון", "block": "בלוק בטון", "frame": "אלומיניום שחור",
    "steel": "פלדה", "floor_epoxy": "אפוקסי", "floor_carpet": "שטיח מקיר לקיר", "floor_concrete": "בטון מוחלק", "floor_rubber": "ריצוף גומי",
    "floor_stone": "ריצוף אבן", "floor_tile": "אריחי פורצלן", "floor_wood": "פרקט עץ", "floor_wood_light": "פרקט עץ בהיר",
    "roof_gravel": "חצץ גג", "grass": "דשא", "garden": "צמחיית גן", "ground": "אדמה", "asphalt": "אספלט", "sidewalk": "מדרכה",
    "paving": "ריצוף חוץ", "paving_light": "ריצוף חוץ בהיר", "deck_stone": "דק אבן", "stone_step": "מדרגות אבן", "pool_tile": "אריחי בריכה",
    "planter": "אדנית מתכת", "soil": "אדמת גן", "hedge": "גדר חיה", "retaining": "קיר תומך, בטון", "stone_wall": "חיפוי אבן",
    "steel_dark": "פלדה שחורה", "wood_dark": "עץ כהה", "stair": "מדרגות בטון", "wood": "עץ אגוז", "fabric": "בד ריפוד", "white": "לבן",
    "leather": "עור", "grey": "אפור", "black": "שחור", "teak": "טיק", "stone_top": "משטח אבן", "stone": "אבן טבעית", "screen": "מסך הקרנה",
    "rug": "שטיח", "marble": "שיש", "linen": "מצעים", "chair": "ריפוד כהה", "leaf": "עלווה", "mirror": "מראה", "ochre": "אוקר",
    "sauna": "עץ סאונה", "tile": "אריחים", "water": "מים", "glass": "זכוכית", "earth_cut": "חתך אדמה", "util_door": "דלת פח",
    "bin_green": "פח ירוק", "bin_orange": "פח כתום", "bin_blue": "פח כחול", "parking": "משטח חניה", "paint_white": "צבע סימון לבן",
    "tyre": "גומי צמיג", "car_red": "רכב אדום", "car_grey": "רכב אפור", "car_white": "רכב לבן", "car_blue": "רכב כחול",
    "car_black": "רכב שחור", "car_silver": "רכב כסוף", "trunk": "גזע עץ",
}
EXTRA_RGB = {"block": (0.62, 0.62, 0.60), "parking": (0.36, 0.37, 0.38), "paint_white": (0.95, 0.95, 0.93), "tyre": (0.03, 0.03, 0.03),
             "trunk": (0.24, 0.17, 0.11), "car_black": (0.02, 0.02, 0.025), "car_red": (0.50, 0.03, 0.03), "car_silver": (0.60, 0.60, 0.62),
             "car_grey": (0.15, 0.16, 0.17), "car_white": (0.85, 0.85, 0.85), "car_blue": (0.03, 0.08, 0.30)}
TRANSPARENCY = {"glass": 70, "water": 45}


def render_colours():
    """The colour table of the render scene (scene84.py imports Blender, so its SPEC dict is read from the source)."""
    src = open(os.path.join(HERE, "scene84.py"), encoding="utf-8").read()
    i = src.index("SPEC = {")
    j = src.index("\nMATS = {}", i)
    spec = ast.literal_eval(src[src.index("{", i):j])
    return {k: v[0] for k, v in spec.items()}


RGB = dict(render_colours())
RGB.update(EXTRA_RGB)
USED = set()


# ------------------------------------------------------------------ solids
def clean(pts, holes, z0, z1, mat):
    """One prism as a list of valid solids: no repeated points, outer ring counter-clockwise, holes clockwise."""
    if z1 - z0 < 0.002:
        return []
    try:
        poly = Polygon(pts, [h for h in (holes or []) if len(h) >= 3])
    except Exception:
        return []
    if not poly.is_valid:
        poly = poly.buffer(0)
    out = []
    for g in (list(poly.geoms) if hasattr(poly, "geoms") else [poly]):
        if g.is_empty or g.area < 1e-4:
            continue
        g = orient(g.simplify(0.001), 1.0)
        ring = lambda r: [[round(x, 4), round(y, 4)] for x, y in list(r.coords)[:-1]]
        ext = ring(g.exterior)
        if len(ext) < 3:
            continue
        USED.add(mat)
        out.append(dict(mat=mat, z0=round(z0, 4), z1=round(z1, 4), pts=ext, holes=[ring(r) for r in g.interiors]))
    return out


def ngon(c, r, n=10, rot=0.0):
    return [(c[0] + r * math.cos(rot + 2 * math.pi * i / n), c[1] + r * math.sin(rot + 2 * math.pi * i / n)) for i in range(n)]


def turned(pts, c, deg):
    a = math.radians(deg)
    return [(c[0] + x * math.cos(a) - y * math.sin(a), c[1] + x * math.sin(a) + y * math.cos(a)) for x, y in pts]


ELEMENTS = []
COUNT = collections.Counter()


def element(name, cat, floor, solids, room=""):
    solids = [s for s in solids if s]
    if not solids:
        return
    COUNT[cat] += 1
    ELEMENTS.append(dict(id="X%04d" % (len(ELEMENTS) + 1), name=name, cat=cat, floor=floor, room=room, solids=solids))


def room_at(fl, solids):
    """The room that holds most of an item, by the centre of its largest solid."""
    big = max(solids, key=lambda s: Polygon(s["pts"]).area)
    c = Polygon(big["pts"]).centroid
    for r in M.rooms_of(fl):
        if M.room_poly(r).buffer(0.05).contains(c):
            return r["name"]
    return ""


# ------------------------------------------------------------------ furniture and fixtures, one element per placed symbol
def _wrap_factory(name):
    orig = getattr(S, name)

    def made(*a, **k):
        c = orig(*a, **k)
        c._kind = name
        return c
    return made


for _n in KIND:
    if hasattr(S, _n):
        setattr(S, _n, _wrap_factory(_n))
_place = S.place
_item = [0]


def place(target, sym, x, y, rot=0.0, dz=0.0):
    n0 = len(target.solids)
    _place(target, sym, x, y, rot, dz)
    _item[0] += 1
    for so in target.solids[n0:]:
        so["item"], so["kind"] = _item[0], getattr(sym, "_kind", "")


S.place = place
D.place = place

for fl, solids in D.furniture_solids().items():
    groups, order = {}, []
    for so in solids:
        if "marker" in so:
            continue
        key = ("item", so["item"]) if "item" in so else ("tag", so.get("tag", ""), len(order))
        if key not in groups:
            groups[key] = dict(kind=so.get("kind", ""), tag=so.get("tag", ""), solids=[])
            order.append(key)
        groups[key]["solids"] += clean(so["pts"], [], so["z0"], so["z1"], so["mat"])
    for key in order:
        g = groups[key]
        if not g["solids"]:
            continue
        name, cat = KIND.get(g["kind"]) or TAG.get(g["tag"]) or (g["tag"] or "ריהוט", "OST_Furniture")
        element(name, cat, fl, g["solids"], room_at(fl, g["solids"]))

# ------------------------------------------------------------------ the rest of the 3D model
G = json.load(open(G3D, encoding="utf-8"))
named = collections.OrderedDict()
for p in G["prisms"]:
    cat, name, mat, fl = p["cat"], p["name"], p["mat"], p["floor"]
    sol = clean(p["pts"], p["holes"], p["z0"], p["z1"], mat)
    if cat in ("wall", "slab", "door", "frame", "furn") or (cat == "stair" and not name) or (cat == "glass" and not name):
        continue  # native Revit elements, or furniture handled above
    if cat == "finish":
        room = {"balcony": "מרפסת", "roof terrace": "מרפסת הגג"}.get(name, name)
        element("ריצוף, " + room, "OST_Floors", fl, sol, room)
    elif cat == "roof":
        element("גמר גג, " + MAT_NAME.get(mat, mat), "OST_Roofs", "R", sol)
    elif cat == "parapet":
        element("מעקה גג בנוי", "OST_Walls", "R", sol)
    elif name:
        named.setdefault((name, fl), []).extend(sol)
    else:
        nm, c = UNNAMED_SITE.get(mat, (MAT_NAME.get(mat, mat), "OST_GenericModel"))
        element(nm, c, fl, sol)
for (name, fl), sol in named.items():
    nm, c = NAMED.get(name, (name, "OST_GenericModel"))
    element(nm, c, fl, sol)

# ------------------------------------------------------------------ parking bays: a pad per bay and the painted lines
BAY_X = (5.8, 8.6, 11.4, 14.2, 17.0)
ZP = M.LEVELS["B"]["z"] + 0.02
for i in range(4):
    element("חניה %d" % (i + 1), "OST_Parking", "B",
            clean([(BAY_X[i] + 0.05, 12.55), (BAY_X[i + 1] - 0.05, 12.55), (BAY_X[i + 1] - 0.05, 17.65), (BAY_X[i] + 0.05, 17.65)], [], ZP, ZP + 0.003, "parking"),
            "חניון")
lines = []
for x in BAY_X[1:-1]:
    lines += clean([(x - 0.05, 12.5), (x + 0.05, 12.5), (x + 0.05, 17.7), (x - 0.05, 17.7)], [], ZP + 0.003, ZP + 0.008, "paint_white")
x = 5.8
while x < 17.0 - 1e-6:  # dashed line between the bays and the walkway behind the cars
    lines += clean([(x, 17.65), (min(x + 0.5, 17.0), 17.65), (min(x + 0.5, 17.0), 17.75), (x, 17.75)], [], ZP + 0.003, ZP + 0.008, "paint_white")
    x += 0.8
element("סימון חניות", "OST_Parking", "B", lines, "חניון")


# ------------------------------------------------------------------ cars and trees from the markers
def car(m):
    c, z, col = m["p"], m["z"], m.get("color") or "car_grey"
    L, W = 4.7, 1.95
    body = [(-L / 2 + 0.25, -W / 2), (L / 2 - 0.35, -W / 2), (L / 2, -W / 2 + 0.35), (L / 2, W / 2 - 0.35), (L / 2 - 0.35, W / 2),
            (-L / 2 + 0.25, W / 2), (-L / 2, W / 2 - 0.25), (-L / 2, -W / 2 + 0.25)]
    cabin = [(-L / 2 + 0.75, -W / 2 + 0.14), (L / 2 - 1.55, -W / 2 + 0.14), (L / 2 - 1.55, W / 2 - 0.14), (-L / 2 + 0.75, W / 2 - 0.14)]
    sol = clean(turned(body, c, m.get("rot", 0.0)), [], z + 0.22, z + 0.80, col)
    sol += clean(turned(cabin, c, m.get("rot", 0.0)), [], z + 0.80, z + 1.42, "black")
    for sx in (-1.35, 1.45):
        for sy in (-W / 2 + 0.02, W / 2 - 0.26):
            wheel = [(sx - 0.33, sy), (sx + 0.33, sy), (sx + 0.33, sy + 0.24), (sx - 0.33, sy + 0.24)]
            sol += clean(turned(wheel, c, m.get("rot", 0.0)), [], z, z + 0.66, "tyre")
    return sol


def tree(m):
    c, z, r = m["p"], m["z"], m["r"]
    if m["kind"] == "cypress":
        sol = clean(ngon(c, 0.09), [], z, z + 0.6, "trunk")
        for k, (f, h0, h1) in enumerate(((0.75, 0.6, 1.4), (1.0, 1.4, 3.0), (0.8, 3.0, 4.2), (0.5, 4.2, 5.2), (0.22, 5.2, 5.9))):
            sol += clean(ngon(c, r * f, 10, 0.3 * k), [], z + h0, z + h1, "hedge")
        return sol
    h = 1.3 + 0.5 * r
    sol = clean(ngon(c, 0.10 + 0.05 * r), [], z, z + h, "trunk")
    for k, (f, t0, t1) in enumerate(((0.62, 0.0, 0.3), (0.92, 0.3, 0.75), (1.0, 0.75, 1.25), (0.85, 1.25, 1.65), (0.5, 1.65, 1.9))):
        sol += clean(ngon(c, r * f, 10, 0.3 * k), [], z + h + r * t0 - 0.2, z + h + r * t1 - 0.2, "leaf")
    return sol


n_car = 0
for m in G["markers"]:
    if m["kind"] == "car":
        n_car += 1
        element("רכב %d" % n_car, "OST_Entourage", m.get("floor", "B"), car(m), "חניון")
    elif m["kind"] in ("olive", "cypress"):
        element("עץ זית" if m["kind"] == "olive" else "ברוש", "OST_Planting", m.get("floor", "S"), tree(m))

# ------------------------------------------------------------------ the designed ground
# A native toposolid follows the finished levels: the natural slope in the garden and around the plot, the cut yards
# (driveway, office court, English court, lawn, north path), with the buildings cut out. Each yard also gets its surface:
# a thin slab where it is level, a small mesh where it slopes. Under a surface the ground is 3 cm lower.
DROP = 0.03
ZONE_NAME = {"drive": "ריצוף רחבת הכניסה", "ocourt": "ריצוף חצר המשרד", "ecourt": "ריצוף החצר האנגלית", "lawn": "מדשאה",
             "npath": "שביל צפוני", "road": "כביש", "walk": "מדרכה"}
FLAT_FROM = {"drive": 4.8, "ocourt": 3.0}      # x from which the ramp of the yard is level, at -3.55
MESHES = []
ground_pts = {}


_cells = {}


def gpoint(x, y, z, gap=0.05):
    """Keep a ground point unless another one is within `gap`: Revit dislikes survey points that almost coincide."""
    cx, cy = int(math.floor(x / gap)), int(math.floor(y / gap))
    for i in (cx - 1, cx, cx + 1):
        for j in (cy - 1, cy, cy + 1):
            for (px, py) in _cells.get((i, j), ()):
                if math.hypot(px - x, py - y) < gap:
                    return
    _cells.setdefault((cx, cy), []).append((x, y))
    ground_pts[(round(x, 3), round(y, 3))] = round(z, 3)


def ring_points(ring, step):
    cs = list(ring.coords)
    for (ax, ay), (bx, by) in zip(cs, cs[1:]):
        n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / step)))
        for i in range(n):
            yield ax + (bx - ax) * i / n, ay + (by - ay) * i / n


def grid_mesh(poly, zf, step, lift):
    """Triangles over a polygon on a square grid, as the 3D model does it."""
    verts, index, tris = [], {}, []

    def vid(x, y):
        k = (round(x, 3), round(y, 3))
        if k not in index:
            index[k] = len(verts)
            verts.append([k[0], k[1], round(zf(k[0], k[1]) + lift, 3)])
        return index[k]
    x0, y0, x1, y1 = poly.bounds
    xi = math.floor(x0 / step) * step
    while xi < x1:
        yi = math.floor(y0 / step) * step
        while yi < y1:
            piece = poly.intersection(sbox(xi, yi, xi + step, yi + step))
            for pp in M.polys(piece):
                if pp.area < 1e-4:
                    continue
                for t in shapely.constrained_delaunay_triangles(pp).geoms:
                    tri = [vid(*c) for c in list(orient(t, 1.0).exterior.coords)[:3]]
                    if len(set(tri)) == 3:
                        tris.append(tri)
            yi += step
        xi += step
    return verts, tris


for name, poly, zf, mat, flat in G3.SURF:
    if poly.is_empty:
        continue
    surfaced = name in ZONE_NAME
    step = 1.0 if name in ("drive", "ocourt", "ecourt", "lawn", "npath", "garden") else 2.5
    inner = poly.buffer(-0.06)
    for g in M.polys(inner):
        x0, y0, x1, y1 = g.bounds
        prep = shapely.prepared.prep(g)
        xi = math.ceil(x0 / step) * step
        while xi <= x1:
            yi = math.ceil(y0 / step) * step
            while yi <= y1:
                if prep.contains(Point(xi, yi)):
                    gpoint(xi, yi, zf(xi, yi) - (DROP if surfaced else 0.0))
                yi += step
            xi += step
        for ring in [g.exterior] + list(g.interiors):
            for x, y in ring_points(ring, min(step, 1.0)):
                gpoint(x, y, zf(x, y) - (DROP if surfaced else 0.0))
    if not surfaced:
        continue
    USED.add(mat)
    if name in ("ecourt", "lawn", "npath"):
        z = zf(*poly.representative_point().coords[0])
        for g in M.polys(poly):
            element(ZONE_NAME[name], "OST_Site", "S", clean(list(g.exterior.coords)[:-1], [list(r.coords)[:-1] for r in g.interiors], z - DROP, z, mat))
    elif name in FLAT_FROM:
        xf = FLAT_FROM[name]
        for g in M.polys(poly.intersection(sbox(xf, -100, 100, 100))):
            element(ZONE_NAME[name], "OST_Site", "S", clean(list(g.exterior.coords)[:-1], [list(r.coords)[:-1] for r in g.interiors], -3.55 - DROP, -3.55, mat))
        ramp = poly.intersection(sbox(-100, -100, xf, 100))
        if not ramp.is_empty:
            v, t = grid_mesh(ramp, zf, 1.0, 0.0)
            MESHES.append(dict(id="T%02d" % (len(MESHES) + 1), name=ZONE_NAME[name] + ", שיפוע", cat="OST_Site", mat=mat, verts=v, tris=t))
    else:  # road and pavement follow the natural ground
        v, t = grid_mesh(poly, zf, 2.5, 0.04)
        MESHES.append(dict(id="T%02d" % (len(MESHES) + 1), name=ZONE_NAME[name], cat="OST_Site", mat=mat, verts=v, tris=t))

bx0, by0, bx1, by1 = G3.REG.bounds
GROUND = dict(
    about="Finished ground as points for a native toposolid; holes are the footprints of the buildings, the pool deck and the entrance stair.",
    name="Villa84 - קרקע מתוכננת", material="garden", level="G",
    boundary=[[bx0, by0], [bx1, by0], [bx1, by1], [bx0, by1]],
    holes=[[[round(x, 3), round(y, 3)] for x, y in list(orient(g, 1.0).exterior.coords)[:-1]] for g in M.polys(G3.holes)],
    points=[[k[0], k[1], z] for k, z in sorted(ground_pts.items())])
USED.add("garden")

# ------------------------------------------------------------------ finishes of the native wall and floor types
WALLS = dict(
    about="Layers of the Villa84 wall types, outside to inside: (thickness m, material, function). The core takes the rest.",
    exterior=[[0.02, "wall_ext", "Finish1"], [None, "block", "Structure"], [0.015, "wall_int", "Finish2"]],
    interior=[[0.015, "wall_int", "Finish1"], [None, "block", "Structure"], [0.015, "wall_int", "Finish2"]],
    floors="concrete")
USED.update(("wall_ext", "wall_int", "block", "concrete"))

materials = {}
for k in sorted(USED):
    rgb = RGB.get(k, (0.6, 0.6, 0.6))
    materials[k] = dict(name="Villa84 - " + MAT_NAME.get(k, k), rgb=[int(round(255 * min(1.0, max(0.0, v) ** (1 / 2.2)))) for v in rgb],
                        transparency=TRANSPARENCY.get(k, 0))

out = dict(units="m", about="Villa 84: furniture, finishes and site for the Revit model. z is relative to +91.00.",
           materials=materials, wall_finish=WALLS, ground=GROUND, elements=ELEMENTS, meshes=MESHES,
           counts=dict(elements=len(ELEMENTS), solids=sum(len(e["solids"]) for e in ELEMENTS), meshes=len(MESHES),
                       triangles=sum(len(m["tris"]) for m in MESHES), ground_points=len(GROUND["points"]), ground_holes=len(GROUND["holes"]),
                       by_category=dict(COUNT)))
json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print("wrote", OUT, os.path.getsize(OUT) // 1024, "KB")
print(json.dumps(out["counts"], ensure_ascii=False))
