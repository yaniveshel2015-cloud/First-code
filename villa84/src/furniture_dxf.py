"""Working drawings of the furniture (a ceiling projector on a lift and a drop-down screen) as editable DXF files for AutoCAD.

Usage: python furniture_dxf.py OUT_DIR
Coordinates in centimetres: x to the right when facing the screen (0 = the common axis of projector, screen and library),
y from the projector axis toward the screen, z up from the finished floor. The sizes are those of the SketchUp dimension sheets
(sk_sheet.py); `check_against_sk()` compares them.
"""
import ast
import os
import re
import sys

import ezdxf

from furn_engine import Dw, Part, R, SCALES, View, box3, cyl, draw_view, new_doc

OUT_DIR = sys.argv[1]
HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ design data (cm)
ZC, ZT, ZS, ZR = 500.0, 506.0, 520.0, 550.0        # ceiling underside, top of the ceiling board, slab underside, roof top
HATCH = (70.0, 60.0)                                # opening in the ceiling: across (x), along (y)
PANEL = (67.0, 57.0, 2.2)
BODY = (50.0, 40.0, 15.8)
LIFT = 185.0
LENS_X, LENS_Z = 10.0, 10.0                         # lens axis: right of the centre, above the underside of the panel
LENS = ((6.2, 3.0), (5.0, 1.2))                     # (radius, length) of the barrel and of the front ring
MAST_X, MAST_R = 18.0, 1.9
SY = 575.0                                          # screen plane
SLOT = (450.0, 8.0)
HOUS = (450.0, 18.0, 14.0)
ROLL_R = 4.0
SCR_W, IMG_W, IMG_H, IMG_B, DROP = 420.0, 398.0, 224.0, 100.0, 408.0
BAR = (422.0, 2.8, 3.0)
LIB = (-195.0, 195.0, 600.0, 640.0)                 # library: x0, x1, front, back (= wall face)
CAB_H = 92.0
SHELF_Z = [CAB_H + k * (ZC - CAB_H) / 9 for k in range(10)]
MARBLE = ((-360.0, -195.0), (195.0, 365.0))
MARBLE_Y = 610.0
ROOM = (-415.0, 420.0)
Y0 = -80.0                                          # where the drawings break the ceiling, behind the projector
ZB = ZC - LIFT                                      # underside of the panel when lowered: 315
ZL = ZB + LENS_Z                                    # lens axis when lowered: 325
LENS_F = BODY[1] / 2 + LENS[0][1] + LENS[1][1]      # front of the lens: 24.2
IMG_T = IMG_B + IMG_H
ZBAR = ZC - DROP                                    # underside of the weight bar when open: 92


def check_against_sk():
    """The same numbers as the SketchUp sheets (metres there)."""
    src = open(os.path.join(HERE, "sk_sheet.py"), encoding="utf-8").read()
    env = {}
    for name in ("W", "D", "ZC", "ZS", "ZR", "LIB", "MARBLE", "MARBLE_Y", "CAB_H", "CX", "SY", "SCR_W", "IMG_W", "IMG_H", "DROP", "IMG_B", "PY",
                 "HATCH", "PANEL", "BODY", "LIFT"):
        m = re.search(r"(?:^|[ ,])%s(?:, [A-Z_, ]+)? = (.+?)(?:  +#.*)?$" % name, src, re.M)
        line = re.search(r"^([A-Z_, ]*\b%s\b[A-Z_, ]*) = (.+?)(?:  +#.*)?$" % name, src, re.M)
        names = [q.strip() for q in line.group(1).split(",")]
        vals = ast.literal_eval(line.group(2))
        env[name] = vals[names.index(name)] if len(names) > 1 else vals
    cx, py = env["CX"], env["PY"]
    pairs = [
        (ZC, env["ZC"] * 100), (ZS, env["ZS"] * 100), (ZR, env["ZR"] * 100), (HATCH, tuple(q * 100 for q in env["HATCH"])),
        (PANEL, tuple(q * 100 for q in env["PANEL"])), (BODY, tuple(q * 100 for q in env["BODY"])), (LIFT, env["LIFT"] * 100),
        (SY, (env["SY"] - py) * 100), (SCR_W, env["SCR_W"] * 100), (IMG_W, env["IMG_W"] * 100), (IMG_H, env["IMG_H"] * 100),
        (IMG_B, env["IMG_B"] * 100), (DROP, env["DROP"] * 100), (CAB_H, env["CAB_H"] * 100),
        (LIB, ((env["LIB"][0] - cx) * 100, (env["LIB"][1] - cx) * 100, (env["LIB"][2] - py) * 100, (env["D"] - py) * 100)),
        (MARBLE, tuple(((a - cx) * 100, (b - cx) * 100) for a, b in env["MARBLE"])), (MARBLE_Y, (env["MARBLE_Y"] - py) * 100),
        (ROOM, (-cx * 100, (env["W"] - cx) * 100)),
    ]
    for mine, theirs in pairs:
        a = mine if isinstance(mine, tuple) else (mine,)
        b = theirs if isinstance(theirs, tuple) else (theirs,)
        flat = lambda t: [q for part in t for q in (part if isinstance(part, tuple) else (part,))]
        assert all(abs(p - q) < 1e-6 for p, q in zip(flat(a), flat(b))), (mine, theirs)
    return len(pairs)


# ------------------------------------------------------------------ the parts
def building():
    plate = R(-400, Y0, 405, LIB[2]).difference(R(-HATCH[0] / 2, -HATCH[1] / 2, HATCH[0] / 2, HATCH[1] / 2))
    plate = plate.difference(R(-SLOT[0] / 2, SY - SLOT[1] / 2, SLOT[0] / 2, SY + SLOT[1] / 2))
    return [box3("slab", "bld", ROOM[0], ROOM[1], Y0, LIB[3] + 30, ZS, ZR, mat="concrete"),
            Part("plate", "bld", "z", plate, ZC, ZT, mat="gypsum"),
            box3("wall", "bld", ROOM[0], ROOM[1], LIB[3], LIB[3] + 30, 0, ZS, mat="concrete"),
            box3("floor", "bld", ROOM[0], ROOM[1], Y0, LIB[3] + 30, -12, 0, mat="concrete")]


def context():
    x0, x1, y0, y1 = LIB
    t, pt = 3.5, 3.6
    L = [box3("plinth", "ctx", x0, x1, y0 + 2, y1, 0, 6, mat="ctx"),
         box3("libback", "ctx", x0 + pt, x1 - pt, y1 - 1.5, y1, 6, ZC - t, mat="ctx")]
    for a, b in ((x0, x0 + pt), (x1 - pt, x1)):
        L.append(box3("libside", "ctx", a, b, y0 + 2, y1, 6, CAB_H - t, mat="ctx"))
        L.append(box3("libside", "ctx", a, b, y0, y1, CAB_H - t, ZC, mat="ctx"))
    for c in (-97.5, 0.0, 97.5):
        L.append(box3("libpart", "ctx", c - pt / 2, c + pt / 2, y0 + 2, y1 - 1.5, 6 + t, CAB_H - t, mat="ctx"))
        L.append(box3("libpart", "ctx", c - pt / 2, c + pt / 2, y0, y1 - 1.5, CAB_H, ZC - t, mat="ctx"))
    L.append(box3("libboard", "ctx", x0 + pt, x1 - pt, y0 + 2, y1 - 1.5, 6, 6 + t, mat="ctx"))
    for k, z in enumerate(SHELF_Z):
        L.append(box3("libboard", "ctx", x0 + pt, x1 - pt, y0, y1 - (0 if k == 9 else 1.5), z - t, z, mat="ctx"))
    for i in range(4):
        L.append(box3("libdoor", "ctx", x0 + i * 97.5 + 0.15, x0 + (i + 1) * 97.5 - 0.15, y0, y0 + 2, 6, CAB_H - t, mat="ctx"))
    for a, b in MARBLE:
        L.append(box3("marble", "ctx", a, b, MARBLE_Y, y1, 0, ZC, mat="ctx"))
    return L


def projector(state):
    zb = ZB if state == "open" else ZC
    body = R(-BODY[0] / 2 + 1.4, -BODY[1] / 2 + 1.4, BODY[0] / 2 - 1.4, BODY[1] / 2 - 1.4).buffer(1.4, 8)
    L = [box3("panel", "proj", -PANEL[0] / 2, PANEL[0] / 2, -PANEL[1] / 2, PANEL[1] / 2, zb, zb + PANEL[2], mat="solid"),
         Part("body", "proj", "z", body, zb + PANEL[2], zb + PANEL[2] + BODY[2], mat="device", rr=(-BODY[0] / 2, -BODY[1] / 2, BODY[0] / 2, BODY[1] / 2, 1.4)),
         cyl("lens1", "proj", "y", (LENS_X, zb + LENS_Z), LENS[0][0], BODY[1] / 2, BODY[1] / 2 + LENS[0][1], mat="device"),
         cyl("lens2", "proj", "y", (LENS_X, zb + LENS_Z), LENS[1][0], BODY[1] / 2 + LENS[0][1], LENS_F, mat="device")]
    for sx in (-MAST_X, MAST_X):
        L.append(cyl("mast", "proj", "z", (sx, 0.0), MAST_R, zb + PANEL[2] + BODY[2], ZS, mat="solid"))
    return L


def screen(state):
    y0, y1 = SY - HOUS[1] / 2, SY + HOUS[1] / 2
    prof = R(y0, ZT, y1, ZS).difference(R(y0 + 0.5, ZT + 0.5, y1 - 0.5, ZS - 0.5)).difference(R(SY - SLOT[1] / 2, ZT - 0.1, SY + SLOT[1] / 2, ZT + 0.6))
    L = [Part("housing", "scr", "x", prof, -HOUS[0] / 2 + 0.5, HOUS[0] / 2 - 0.5, mat="solid"),
         Part("cap", "scr", "x", R(y0, ZT, y1, ZS), -HOUS[0] / 2, -HOUS[0] / 2 + 0.5, mat="solid"),
         Part("cap", "scr", "x", R(y0, ZT, y1, ZS), HOUS[0] / 2 - 0.5, HOUS[0] / 2, mat="solid"),
         cyl("roller", "scr", "x", (SY + ROLL_R, 513.0), ROLL_R, -215, 215, mat="device")]
    if state == "open":
        L += [box3("fabric", "scr", -SCR_W / 2, SCR_W / 2, SY - 0.05, SY + 0.05, ZBAR + BAR[2], 513.0, mat="solid"),
              box3("image", "scr", -IMG_W / 2, IMG_W / 2, SY - 0.1, SY - 0.05, IMG_B, IMG_T, only={"+y"}, lay="F-SCREEN-IMAGE"),
              box3("bar", "scr", -BAR[0] / 2, BAR[0] / 2, SY - BAR[1] / 2, SY + BAR[1] / 2, ZBAR, ZBAR + BAR[2], mat="solid")]
    else:
        L.append(box3("bar", "scr", -BAR[0] / 2, BAR[0] / 2, SY - BAR[1] / 2, SY + BAR[1] / 2, ZC, ZC + BAR[2], mat="solid"))
    return L


def ghosts():
    """The closed state, drawn dashed in the open-state views."""
    G = [p for p in projector("closed") if p.name != "mast"] + [p for p in screen("closed") if p.name == "bar"]
    for p in G:
        p.ghost = True
    return G


OPEN = building() + context() + projector("open") + screen("open") + ghosts()
CLOSED = building() + context() + projector("closed") + screen("closed")
UNIT = projector("open")

# ------------------------------------------------------------------ sheet frame
PW, PH, MARG, TB = 42.0, 29.7, 1.0, 1.6     # A3 landscape, border margin and title strip, paper centimetres


def area(s):
    """Drawing area of a sheet in local cm: x0, y0, x1, y1."""
    return (MARG * s, (MARG + TB) * s, (PW - MARG) * s, (PH - MARG) * s)


def frame(dw, no, total, title, sub, scale_txt):
    s = dw.s
    W, H, m, tb = PW * s, PH * s, MARG * s, TB * s
    dw.pline([(0, 0), (W, 0), (W, H), (0, H)], "F-PAPER-EDGE", closed=True)
    dw.pline([(m, m), (W - m, m), (W - m, H - m), (m, H - m)], "F-FRAME", closed=True)
    dw.pline([(m, m + tb), (W - m, m + tb)], "F-FRAME")
    cells = [(11.5, "פרויקט גמר · וילה במגרש 84", "הרהיט: מקרן נסתר ומסך יורד", None, 3.4, False),
             (13.0, "שם השרטוט", title, sub, 4.6, True), (4.0, "קנה מידה", scale_txt, None, 4.6, True),
             (3.0, "יחידות", "ס״מ", None, 4.0, False), (5.5, "שם ותאריך", "", None, 3.0, False), (3.0, "גיליון", "%d/%d" % (no, total), None, 4.6, True)]
    x = W - m
    for w, cap, main, sub2, hh, bold in cells:
        xr = x - 0.25 * s
        dw.text((xr, m + 1.33 * s), cap, 1.9, "mr", layer="F-TITLES")
        if main:
            dw.text((xr, m + (0.80 if sub2 else 0.62) * s), main, hh, "mr", bold=bold, layer="F-TITLES")
        if sub2:
            dw.text((xr, m + 0.27 * s), sub2, 2.2, "mr", layer="F-TITLES")
        x -= w * s
        if x > m + 1e-6:
            dw.pline([(x, m), (x, m + tb)], "F-FRAME")


def centred(dw, ext):
    """A drawer whose origin puts the extents (h0, v0, h1, v1) in the middle of the sheet's drawing area."""
    a = area(dw.s)
    return dw.at((a[0] + a[2]) / 2 - (ext[0] + ext[2]) / 2, (a[1] + a[3]) / 2 - (ext[1] + ext[3]) / 2)


def view_title(dw, p, name, scale_txt):
    s = dw.s
    dw.text(p, name, 3.6, "mc", bold=True, layer="F-TITLES")
    dw.text((p[0], p[1] - 0.5 * s), "קנ״מ " + scale_txt, 2.4, "mc", layer="F-TITLES")


# ------------------------------------------------------------------ general views, 1:25
WIN_LONG = (-75.0, -12.0, 685.0, 552.0)             # y, z
WIN_WIDE = (-420.0, -12.0, 425.0, 552.0)            # x, z
EXT_LONG = (-125.0, -66.0, 745.0, 560.0)
EXT_WIDE = (-470.0, -80.0, 490.0, 560.0)
OPEN_NG = [p for p in OPEN if not p.ghost]


def side_view(dw, V, section):
    """What the two side elevations and section A-A share (h = +-y, v = z): the beam, the dimensions and the notes."""
    P, sg = V.pt, V.hsg
    a = P(y=LENS_F, z=ZL)
    dw.beam(a, P(y=SY, z=IMG_T))
    dw.beam(a, P(y=SY, z=IMG_B))
    dw.chain(V.H(-30, 0, 30, 566, SY, 584, 600, 640, 670), -12, -30)
    if section:
        dw.chain(V.H(SY - SLOT[1] / 2, SY + SLOT[1] / 2), ZC, ZC - 10)
    dw.chain(V.H(0, SY, LIB[2]), -12, -44)
    dw.chain(V.H(LENS_F, SY), -12, -58)
    hp, hs = sg * -75.0, sg * 685.0
    dw.chain((0, ZB, ZB + 18, ZC, ZS, ZR), hp, hp - sg * 20, "V")
    dw.chain((ZB, ZC), hp, hp - sg * 34, "V")
    dw.chain((0, ZBAR, IMG_B, IMG_T, ZC, ZS, ZR), hs, hs + sg * 20, "V")
    dw.chain((ZBAR, ZC), hs, hs + sg * 34, "V")
    dw.chain((0, ZC), hs, hs + sg * 48, "V")
    dw.chain(V.H(-PANEL[1] / 2, PANEL[1] / 2), ZB, ZB - 16)
    dw.chain(V.H(-BODY[1] / 2, BODY[1] / 2), ZB, ZB - 30)
    dw.note(P(y=12, z=ZC + 10), P(y=75, z=ZC - 28), "מצב סגור: המקרן בחלל התקרה", "הלוח בקו התקרה")
    dw.note(P(y=MAST_R, z=425), P(y=75, z=418), "תורן טלסקופי", "מהלך 185")
    dw.note(P(y=14, z=ZB + 14), P(y=75, z=ZB + 52), "מקרן במצב הקרנה", "ציר העדשה +325")
    dw.note(P(y=320, z=258), P(y=320, z=372), "קרן ההקרנה")
    dw.note(P(y=SY, z=200), P(y=SY - 70, z=230), "בד המסך", "420 × 405")
    dw.note(P(y=SY, z=ZBAR + 1.5), P(y=SY - 70, z=ZBAR + 25), "מוט משקולת", "422 × 2.8 × 3")
    dw.note(P(y=SY - 9, z=ZT + 7), P(y=SY - 78, z=ZC - 82), "בית הגליל, בחלל התקרה", "450 × 18 × 14")
    dw.note(P(y=620, z=60), P(y=540, z=45), "ספרייה (רקע)")
    dw.text(P(y=300, z=ZR + 6), "תקרת בטון, עובי 30", 2.3)
    dw.text(P(y=300, z=ZC - 12), "תקרה צפה, חלל של 20 מעליה", 2.3)
    dw.text(P(y=300, z=12), "רצפת הסלון ±0", 2.3)


def sheet_plan_open(dw):
    V = View("-z", "+y", "-x", win=(-75, -255, 685, 255), skip={"slab", "floor"}, hidden={"plate", "bar"})
    dw = centred(dw, (-120, -318, 760, 300))
    draw_view(dw, OPEN_NG, V)
    a = (LENS_F, -LENS_X)
    dw.beam(a, (SY, IMG_W / 2))
    dw.beam(a, (SY, -IMG_W / 2))
    # along the room (y)
    dw.chain((-30, 0, 30, 566, SY, 584, 600, 640), -255, -272)
    dw.chain((0, SY, LIB[2]), -255, -286)
    dw.chain((LENS_F, SY), -255, -300)
    dw.chain((-HATCH[1] / 2, HATCH[1] / 2), 35, 52, tpos=9)
    dw.chain((-PANEL[1] / 2, PANEL[1] / 2), 35, 66, tpos=9)
    dw.chain((-BODY[1] / 2, BODY[1] / 2), 35, 80, tpos=9)
    dw.chain((SY - SLOT[1] / 2, SY + SLOT[1] / 2), 225, 240)
    # across (x): the projector end, then the screen end
    for k, w in enumerate((HATCH[0], PANEL[0], BODY[0], 2 * MAST_X)):
        dw.chain((-w / 2, w / 2), -30, -48 - 14 * k, "V", tpos=10)
    dw.chain((-225, -210, -199, 199, 210, 225), 685, 702, "V", tpos=60)
    for k, w in enumerate((SCR_W, HOUS[0], LIB[1] - LIB[0])):
        dw.chain((-w / 2, w / 2), 685, 716 + 14 * k, "V", tpos=60)
    dw.secmark((-108, -LENS_X), (762, -LENS_X), (0, 1), "A")
    dw.secmark((0, -292), (0, 292), (1, 0), "B")
    dw.note((20, 22), (95, 120), "מקרן על ליפט", "גוף 50 × 40, לוח 67 × 57")
    dw.note((-34, -29), (-60, -135), "פתח בתקרה", "70 × 60")
    dw.note((0, -MAST_X), (60, -150), "2 תרנים טלסקופיים", "קוטר 3.8, מרחק 36")
    dw.note((300, 62), (300, 150), "קרן ההקרנה")
    dw.note((SY - 9, 120), (470, 170), "בית הגליל, מעל התקרה", "450 × 18 × 14")
    dw.note((SY, -150), (470, -190), "המסך יורד דרך חריץ בתקרה", "חריץ 450 × 8, בד 420")
    dw.note((620, 90), (535, 200), "ספרייה (רקע) 390 × 40")
    dw.note((625, -230), (560, -238), "לוח שיש (רקע)")
    dw.text((655, 266), "קיר המדיה", 2.3)


def sheet_plan_closed(dw):
    V = View("+z", "+y", "-x", cut=499.0, win=(-75, -255, 685, 255), skip={"floor"}, hidden={"body", "lens1", "lens2", "housing", "cap", "roller", "mast"})
    dw = centred(dw, (-120, -318, 760, 300))
    draw_view(dw, CLOSED, V)
    dw.center((-62, 0), (LIB[2] - 6, 0))
    dw.chain((-30, 0, 30, 566, SY, 584, 600, 640), -255, -272)
    dw.chain((0, SY, LIB[2]), -255, -286)
    dw.chain((-HATCH[1] / 2, HATCH[1] / 2), 35, 52, tpos=9)
    dw.chain((-PANEL[1] / 2, PANEL[1] / 2), 35, 66, tpos=9)
    dw.chain((SY - SLOT[1] / 2, SY + SLOT[1] / 2), 225, 240)
    dw.chain((-HATCH[0] / 2, HATCH[0] / 2), -30, -48, "V", tpos=14)
    dw.chain((-PANEL[0] / 2, PANEL[0] / 2), -30, -62, "V", tpos=14)
    dw.chain((-225, -211, 211, 225), 685, 702, "V", tpos=60)
    dw.chain((-225, 225), 685, 716, "V", tpos=60)
    dw.chain((-195, 195), 685, 730, "V", tpos=60)
    dw.note((25, 20), (95, 120), "לוח הסגירה, בגוון התקרה", "67 × 57, מרווח היקפי 1.5")
    dw.note((-20, -18), (-60, -135), "המקרן מעל הלוח (נסתר)", "50 × 40")
    dw.note((SY, -120), (470, -170), "מוט המשקולת סוגר את החריץ", "מוט 422 × 2.8, חריץ 450 × 8")
    dw.note((SY - 9, 120), (470, 170), "בית הגליל, מעל התקרה (נסתר)", "450 × 18")
    dw.note((620, 90), (535, 200), "ספרייה (רקע)")
    dw.note((625, -230), (560, -238), "לוח שיש (רקע)")
    dw.text((300, 60), "תקרה צפה", 2.6)
    dw.text((300, 12), "ציר הרהיט", 2.2)
    dw.text((655, 266), "קיר המדיה", 2.3)


def front_dims(dw, V, context_chain):
    dw.chain(V.H(-225, -210, -199, 199, 210, 225), -12, -30)
    dw.chain(V.H(-210, 210), -12, -44)
    dw.chain(V.H(-225, 225), -12, -58)
    if context_chain:
        dw.chain(V.H(ROOM[0], MARBLE[0][0], LIB[0], LIB[1], MARBLE[1][1], ROOM[1]), -12, -72)
    hr, hl = V.win[2], V.win[0]
    dw.chain((0, ZBAR, IMG_B, IMG_T, ZC, ZS, ZR), hr, hr + 20, "V")
    dw.chain((ZBAR, ZC), hr, hr + 34, "V")
    dw.chain((0, ZC), hr, hr + 48, "V")
    dw.chain((0, ZB, ZB + 18, ZC, ZS, ZR), hl, hl - 20, "V")
    dw.chain((ZB, ZC), hl, hl - 34, "V")
    dw.chain((-PANEL[0] / 2, PANEL[0] / 2), ZB, ZB - 16, tpos=9)
    dw.chain((-BODY[0] / 2, BODY[0] / 2), ZB, ZB - 30, tpos=9)
    dw.chain((-MAST_X, MAST_X), 440, 440, tpos=9)
    for x in (-277.5, 280.0):
        dw.pline([(x, 0), (x, ZC)], "F-CONTEXT")
    dw.center((0, -6), (0, ZR + 4))
    dw.text((-287, 300), "שיש (רקע)", 2.4, rot=90)
    dw.text((290, 300), "שיש (רקע)", 2.4, rot=90)
    dw.text((-100, 46), "ארון הספרייה (רקע)", 2.4)


def sheet_front(dw):
    V = View("+y", "+x", "+z", cut=-60.0, win=WIN_WIDE)
    dw = centred(dw, EXT_WIDE)
    draw_view(dw, OPEN, V)
    front_dims(dw, V, True)
    dw.text((-100, 200), "שטח התמונה", 3.2)
    dw.text((-100, 182), "398 × 224 · יחס 16:9 · אלכסון 180״", 2.4)
    dw.note((30, ZB + 10), (75, ZB + 55), "מקרן במצב הקרנה (מבט מאחור)", "לוח 67, גוף 50, גובה 18")
    dw.note((MAST_X + MAST_R, 400), (75, 415), "2 תרנים טלסקופיים", "מרחק 36")
    dw.note((-150, 430), (-120, 395), "פס שחור עליון 176")
    dw.note((-204.5, 250), (-150, 270), "שוליים שחורים 11")
    dw.note((150, ZBAR + 1.5), (95, ZBAR + 24), "מוט משקולת 422 × 3")
    dw.note((-120, ZT + 7), (-150, ZC - 30), "בית הגליל, בחלל התקרה", "450 × 18 × 14")
    dw.note((20, ZC + 8), (75, ZC - 30), "מצב סגור: המקרן בחלל התקרה")


def sheet_back(dw):
    V = View("-y", "-x", "+z", cut=592.0, win=(-425.0, -12.0, 420.0, 552.0), hidden={"proj"})
    dw = centred(dw, (-475, -80, 485, 560))
    draw_view(dw, OPEN, V)
    dw.chain(V.H(-225, -210, 210, 225), -12, -30)
    dw.chain(V.H(-225, 225), -12, -44)
    hr, hl = V.win[2], V.win[0]
    dw.chain((0, ZBAR, ZC, ZS, ZR), hr, hr + 20, "V")
    dw.chain((0, ZC), hr, hr + 34, "V")
    dw.chain((0, ZB, ZB + 18, ZC), hl, hl - 20, "V")
    dw.center((0, -6), (0, ZR + 4))
    dw.text((-110, 230), "גב המסך: בד שחור", 3.0)
    dw.text((-110, 212), "420 × 405", 2.4)
    dw.note(V.pt(x=-40, z=ZB + 10), V.pt(x=-95, z=ZB + 60), "המקרן, נסתר מאחורי המסך", "קו מקווקו")
    dw.note(V.pt(x=-150, z=ZBAR + 1.5), V.pt(x=-95, z=ZBAR + 24), "מוט משקולת 422 × 3")
    dw.note(V.pt(x=120, z=ZT + 7), V.pt(x=150, z=ZC - 30), "בית הגליל, בחלל התקרה", "450 × 18 × 14")
    dw.note(V.pt(x=-20, z=ZC + 8), V.pt(x=-95, z=ZC - 30), "מצב סגור: המקרן בחלל התקרה")
    dw.text((-110, 46), "הספרייה והקיר מאחורי נקודת המבט", 2.3)


def sheet_side(dw, right):
    V = View("-x", "+y", "+z", cut=380.0, win=WIN_LONG) if right else View("+x", "-y", "+z", cut=-380.0, win=(-685.0, -12.0, 75.0, 552.0))
    dw = centred(dw, EXT_LONG if right else (-745.0, -66.0, 125.0, 560.0))
    draw_view(dw, OPEN, V)
    side_view(dw, V, False)
    dw.note(V.pt(y=625, z=300), V.pt(y=540, z=300), "לוח שיש (רקע)")


def sheet_section_a(dw):
    V = View("-x", "+y", "+z", cut=LENS_X, win=WIN_LONG)
    dw = centred(dw, EXT_LONG)
    draw_view(dw, OPEN, V)
    side_view(dw, V, True)
    dw.circle((0, ZC + 9), 44, "F-TEXT", lt="DASHED")
    dw.text((-8, ZC - 44), "פרט 1 · גיליון 10", 2.4, "mr", bold=True)
    dw.circle((SY, ZC + 9), 32, "F-TEXT", lt="DASHED")
    dw.text((SY - 46, ZC - 20), "פרט 2 · גיליון 11", 2.4, "mr", bold=True)
    dw.circle((SY, ZBAR + 4), 16, "F-TEXT", lt="DASHED")
    dw.text((SY - 20, ZBAR - 4), "פרט 3 · גיליון 11", 2.4, "mr", bold=True)


def sheet_section_b(dw):
    V = View("+y", "+x", "+z", cut=0.0, win=WIN_WIDE)
    dw = centred(dw, EXT_WIDE)
    draw_view(dw, OPEN, V)
    front_dims(dw, V, False)
    dw.chain((-HATCH[0] / 2, HATCH[0] / 2), ZC, ZC - 16, tpos=11)
    dw.text((-100, 200), "שטח התמונה", 3.2)
    dw.text((-100, 182), "398 × 224", 2.4)
    dw.note((30, ZB + 10), (75, ZB + 55), "המקרן בחתך", "לוח 67 × 2.2, גוף 50 × 15.8")
    dw.note((MAST_X + MAST_R, 400), (75, 415), "תורן טלסקופי, קוטר 3.8")
    dw.note((22, ZC + 8), (75, ZC - 30), "מצב סגור: המקרן בחלל התקרה")
    dw.note((-150, ZT + 7), (-120, ZC - 30), "בית הגליל (מאחור)")
    dw.circle((0, ZC + 9), 52, "F-TEXT", lt="DASHED")
    dw.text((-56, ZC - 62), "פרט 1 · גיליון 10", 2.4, "mr", bold=True)


# ------------------------------------------------------------------ the projector unit, 1:5
def unit_elev(dw, kind):
    """One elevation of the lowered projector unit. Local origin: the axis of the unit; z as in the room."""
    zt = ZB + 30.0
    V = {"front": View("-y", "-x", "+z", win=(-40, ZB - 1, 40, zt)), "back": View("+y", "+x", "+z", win=(-40, ZB - 1, 40, zt)),
         "right": View("-x", "+y", "+z", win=(-36, ZB - 1, 36, zt)), "left": View("+x", "-y", "+z", win=(-36, ZB - 1, 36, zt))}[kind]
    draw_view(dw, UNIT, V)
    wide = kind in ("front", "back")
    for h in ((-MAST_X, MAST_X) if wide else (0.0,)):
        dw.breakline((h - MAST_R - 1.2, zt), (h + MAST_R + 1.2, zt))
    pw, bw = (PANEL[0], BODY[0]) if wide else (PANEL[1], BODY[1])
    dw.chain((-pw / 2, -bw / 2, bw / 2, pw / 2), ZB, ZB - 3.6, tpos=3)
    dw.chain((-pw / 2, pw / 2), ZB, ZB - 6.4, tpos=3)
    hr = pw / 2
    dw.chain((ZB, ZB + PANEL[2], ZB + 18), hr, hr + 3.6, "V")
    dw.chain((ZB, ZB + 18), hr, hr + 6.4, "V")
    if wide:
        dw.chain((-MAST_X, MAST_X), zt - 4, zt - 4, tpos=3)
        dw.center((0, ZB - 1.5), (0, zt + 1.5))
    else:
        dw.center((0, ZB + 18.5), (0, zt + 1.5))
    if kind == "front":
        hx = V.pt(x=LENS_X)[0]
        dw.center((hx - 8, ZL), (hx + 8, ZL))
        dw.center((hx, ZL - 8), (hx, ZL + 8))
        dw.chain(sorted((hx, 0.0)), ZB + 18, ZB + 21.5)
        dw.chain((ZB, ZL), -pw / 2, -pw / 2 - 3.6, "V", tpos=ZB + 2.1)
        dw.dim((hx, ZL - LENS[1][0]), (hx, ZL + LENS[1][0]), -pw / 2 - 7.0, "V", txt="%%c<>")
        dw.dim((hx, ZL - LENS[0][0]), (hx, ZL + LENS[0][0]), -pw / 2 - 10.4, "V", txt="%%c<>")
        dw.note((hx + 3.2, ZL - 3.6), (4, ZB + 5.5), "עדשה")
        dw.note((MAST_X + MAST_R, ZB + 25), (25, ZB + 22), "תורן, קוטר 3.8")
    if kind == "right":
        dw.chain((BODY[1] / 2, BODY[1] / 2 + LENS[0][1], LENS_F), ZB + 18, ZB + 21.5)
        dw.chain((BODY[1] / 2, LENS_F), ZB + 18, ZB + 24.5)
        dw.chain((ZB, ZL), -pw / 2, -pw / 2 - 3.6, "V")
        dw.center((BODY[1] / 2 - 4, ZL), (LENS_F + 5, ZL))
        dw.note((LENS_F, ZL - 3), (35, ZB + 3), "עדשה")


def sheet_unit_views(dw):
    a = area(dw.s)
    cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2
    slots = (("front", "חזית קדמית (צד העדשה)", -45, 30), ("back", "חזית אחורית", 52, 30), ("right", "חזית צד ימין", -45, -32), ("left", "חזית צד שמאל", 52, -32))
    for kind, name, dx, dy in slots:
        d = dw.at(cx + dx, cy + dy - (ZB + 12))
        unit_elev(d, kind)
        view_title(d, (0, ZB - 12.5), name, "1:5")
    dw.text((a[2] - 3, a[3] - 4), "יחידת המקרן במצב הקרנה. תחתית הלוח בגובה 315 מהרצפה.", 2.4, "mr")
    dw.text((a[2] - 3, a[3] - 7), "התרנים קטועים בשרטוט: הם ממשיכים עד תקרת הבטון.", 2.4, "mr")


def unit_plan(dw):
    V = View("-z", "+y", "-x", win=(-39, -41, 39, 41), skip={"slab", "floor"})
    draw_view(dw, [p for p in building() if p.name == "plate"] + UNIT, V)
    dw.center((-37, 0), (37, 0))
    dw.center((0, -39), (0, 39))
    dw.chain((-30, -28.5, -20, 20, 28.5, 30), -35, -40, tpos=4)
    dw.chain((-28.5, 28.5), -35, -43, tpos=4)
    dw.chain((-30, 30), -35, -46, tpos=4)
    dw.chain((-35, -33.5, -25, 25, 33.5, 35), -30, -35, "V", tpos=4)
    dw.chain((-33.5, 33.5), -30, -38, "V", tpos=4)
    dw.chain((-35, 35), -30, -41, "V", tpos=4)
    dw.chain((-MAST_X, 0, MAST_X), 30, 34.5, "V")
    dw.chain((-LENS_X, 0), 30, 37.5, "V")
    dw.chain((BODY[1] / 2, LENS_F), 35, 38.5)
    dw.note((23.6, 19), (10, 44), "פינות הגוף מעוגלות, רדיוס 1.4")
    dw.note((-1.4, MAST_X + 1), (-26, 44), "תורן, קוטר 3.8")
    dw.text((-9, 5), "גוף המקרן", 2.4)
    dw.text((-9, 1.5), "50 × 40", 2.2)
    dw.text((-9, -29), "לוח סגירה 67 × 57", 2.2)
    dw.text((24.5, -31.5), "עדשה", 2.2)


def unit_section(dw, along):
    """The closed state inside the ceiling. along=True: section A-A (through the lens); else section B-B (across)."""
    win = (-41, ZC - 4, 41, ZS + 9)
    V = View("-x", "+y", "+z", cut=LENS_X, win=win) if along else View("+y", "+x", "+z", cut=0.0, win=win)
    draw_view(dw, [p for p in building() if p.name in ("slab", "plate")] + projector("closed"), V)
    pw, bw, hw = (PANEL[1], BODY[1], HATCH[1]) if along else (PANEL[0], BODY[0], HATCH[0])
    dw.chain((-hw / 2, -pw / 2, -bw / 2, bw / 2, pw / 2, hw / 2), ZC, ZC - 4.5)
    dw.chain((-pw / 2, pw / 2), ZC, ZC - 7.5)
    dw.chain((-hw / 2, hw / 2), ZC, ZC - 10.5)
    dw.chain((ZC, ZC + PANEL[2], ZC + 18, ZS), 41, 44.5, "V")
    dw.chain((ZC, ZS), 41, 48, "V")
    dw.chain((ZC, ZT, ZS), -41, -44.5, "V")
    if along:
        dw.center((BODY[1] / 2 - 4, ZC + LENS_Z), (LENS_F + 5, ZC + LENS_Z))
        dw.text((34, ZC + LENS_Z + 2.2), "ציר העדשה", 2.0)
        dw.text((34, ZC + LENS_Z - 2.2), "+510", 2.0)
    dw.text((0, ZS + 11), "תקרת בטון", 2.3)
    dw.text((-35.5, ZT + 7.5), "חלל", 2.0)
    dw.text((-35.5, ZT + 4.5), "התקרה", 2.0)
    dw.text((-36, ZC + 3), "גבס", 2.0)


def sheet_unit_details(dw):
    a = area(dw.s)
    cy = (a[1] + a[3]) / 2
    d = dw.at(a[0] + 54, cy + 5)
    unit_plan(d)
    view_title(d, (0, -53), "יחידת המקרן, תוכנית (מבט מלמעלה)", "1:5")
    for k, (along, name) in enumerate(((True, "פרט 1א: מצב סגור, חתך A–A"), (False, "פרט 1ב: מצב סגור, חתך B–B"))):
        d = dw.at(a[0] + 150, cy + (36 if k == 0 else -27) - (ZC + 12))
        unit_section(d, along)
        view_title(d, (0, ZC - 16.5), name, "1:5")
    dw.text((a[2] - 3, a[1] + 3), "במצב פתוח הלוח והמקרן יורדים 185, עד שתחתית הלוח בגובה 315.", 2.3, "mr")


# ------------------------------------------------------------------ the screen, 1:2
def sheet_screen_details(dw):
    a = area(dw.s)
    cy = (a[1] + a[3]) / 2
    # housing, roller and slot
    V = View("-x", "+y", "+z", cut=LENS_X, win=(SY - 15, ZC - 5, SY + 31, ZS + 6))
    parts = [p for p in building() if p.name in ("slab", "plate")] + context() + screen("open") + [p for p in ghosts() if p.name == "bar"]
    d = dw.at(a[0] + 28 - SY, cy - 1 - (ZC + 6))
    draw_view(d, parts, V)
    d.chain((SY - 9, SY - 4, SY, SY + 4, SY + 9), ZC, ZC - 7.5)
    d.chain((SY - 9, SY + 9), ZC, ZC - 9.0, tpos=SY + 5)
    d.chain((SY, LIB[2]), ZC, ZC - 10.5)
    d.chain((ZC, ZT, ZS), SY - 15, SY - 17, "V", tpos=ZC + 4.6)
    d.chain((ZC, ZC + BAR[2]), SY - 15, SY - 18.5, "V")
    d.dim((SY + ROLL_R, 509.0), (SY + ROLL_R, 517.0), SY + 12.5, "V", txt="%%c<>")
    d.dim((SY - BAR[1] / 2, ZC), (SY + BAR[1] / 2, ZC), ZC - 3.2, "H", loc=(SY - BAR[1] / 2 - 1.3, ZC - 3.2), ov={"dimtmove": 2})
    d.breakline((SY - 2.0, ZC - 5), (SY + 2.0, ZC - 5))
    d.note((SY + ROLL_R + 2.5, 515.5), (SY + 13, 517.5), "גליל המסך")
    d.note((SY - 8.8, 512), (SY - 13, 516), "בית הגליל: פרופיל אלומיניום", "דופן 0.5")
    d.note((SY, 503.5), (SY - 13, 503), "בד המסך")
    d.note((SY + 1.2, ZC + 1.2), (SY + 10, ZC - 2.5), "מוט המשקולת במצב סגור", "סוגר את החריץ בקו התקרה")
    d.text((SY + 22, ZC + 3), "תקרה צפה", 2.3)
    d.text((SY + 8, ZS + 7.2), "תקרת בטון", 2.3)
    d.note((LIB[2] + 4, ZC - 2), (SY + 22, ZC - 4.2), "ספרייה (רקע)")
    view_title(d, (SY + 8, ZC - 14), "פרט 2: בית הגליל והחריץ, חתך A–A", "1:2")
    # bottom of the open screen
    V2 = View("-x", "+y", "+z", cut=LENS_X, win=(SY - 9, ZBAR - 4, SY + 9, ZBAR + 16))
    d2 = dw.at(a[0] + 66 - SY, cy - 2 - (ZBAR + 6))
    draw_view(d2, screen("open"), V2)
    d2.breakline((SY - 2.5, ZBAR + 16), (SY + 2.5, ZBAR + 16))
    d2.chain((SY - BAR[1] / 2, SY + BAR[1] / 2), ZBAR, ZBAR - 2.2)
    d2.chain((ZBAR, ZBAR + BAR[2]), SY + BAR[1] / 2, SY + 4.5, "V")
    d2.note((SY, ZBAR + 10), (SY - 4, ZBAR + 12), "בד המסך")
    d2.note((SY - 1, ZBAR + 1.5), (SY - 4, ZBAR + 4), "מוט משקולת", "אלומיניום")
    d2.text((SY, ZBAR - 5.2), "תחתית המוט +92 מהרצפה", 2.2)
    view_title(d2, (SY, ZBAR - 9), "פרט 3: תחתית המסך הפתוח", "1:2")


# ------------------------------------------------------------------ sheets and files
SHEETS = [  # key, group, scale, layout name, title, subtitle, drawing function
    ("plan_open", "plans", 25, "01-Plan-open", "תוכנית, מצב פתוח", "מבט מלמעלה, תקרת הבטון הוסרה", sheet_plan_open),
    ("plan_closed", "plans", 25, "02-Plan-closed", "תוכנית תקרה, מצב סגור", "מבט מלמטה אל התקרה", sheet_plan_closed),
    ("front", "elev", 25, "03-Front", "חזית קדמית", "מבט מהספה אל המסך, מצב פתוח", sheet_front),
    ("back", "elev", 25, "04-Back", "חזית אחורית", "מבט מקיר המדיה אל הסלון, מצב פתוח", sheet_back),
    ("right", "elev", 25, "05-Right", "חזית צד ימין", "מצב פתוח, המצב הסגור בקו מקווקו", lambda dw: sheet_side(dw, True)),
    ("left", "elev", 25, "06-Left", "חזית צד שמאל", "מצב פתוח, המצב הסגור בקו מקווקו", lambda dw: sheet_side(dw, False)),
    ("sec_a", "sect", 25, "07-Section-AA", "חתך A–A", "לאורך, דרך ציר העדשה והמסך", sheet_section_a),
    ("sec_b", "sect", 25, "08-Section-BB", "חתך B–B", "לרוחב, דרך המקרן, מבט אל המסך", sheet_section_b),
    ("unit_views", "elev", 5, "09-Projector-views", "יחידת המקרן, 4 חזיתות", "מצב הקרנה", sheet_unit_views),
    ("unit_details", "sect", 5, "10-Projector-details", "יחידת המקרן, תוכנית וחתכים", "תוכנית במצב פתוח, חתכים במצב סגור", sheet_unit_details),
    ("screen_details", "sect", 2, "11-Screen-details", "המסך, פרטי חתך", "בית הגליל, החריץ ומוט המשקולת", sheet_screen_details),
]
GAP = 4.0  # paper cm between sheets in model space


def build(keys, fname, head):
    doc = new_doc()
    msp = doc.modelspace()
    chosen = [sh for sh in SHEETS if sh[0] in keys]
    placed = []
    y = 0.0
    for s in SCALES:
        row = [sh for sh in chosen if sh[2] == s]
        if not row:
            continue
        per_row = 4 if s == 25 else 6
        for i, sh in enumerate(row):
            col, r = i % per_row, i // per_row
            x0, y0 = col * (PW + GAP) * s, y - r * (PH + GAP) * s - PH * s
            dw = Dw(msp, x0, y0, s)
            no = SHEETS.index(sh) + 1
            frame(dw, no, len(SHEETS), sh[4], sh[5], "1:%d" % s)
            sh[6](dw)
            placed.append((sh[3], x0, y0, s))
        rows = (len(row) - 1) // per_row + 1
        msp.add_text("%s · גיליונות בקנה מידה 1:%d" % (head, s), height=1.0 * s,
                     dxfattribs={"layer": "F-TITLES", "style": "HEB-BOLD"}).set_placement((0, y + 0.6 * s))
        y -= rows * (PH + GAP) * s + 3.0 * max(s, 12)
    for name, x0, y0, s in placed:
        lay = doc.layouts.new(name)
        lay.page_setup(size=(PW * 10, PH * 10), margins=(0, 0, 0, 0), units="mm")
        vp = lay.add_viewport(center=(PW * 5, PH * 5), size=(PW * 10, PH * 10), view_center_point=(x0 + PW * s / 2, y0 + PH * s / 2), view_height=PH * s)
        vp.dxf.layer = "F-VIEWPORT"
        vp.dxf.flags = vp.dxf.flags | 16384          # display locked
    if "Layout1" in doc.layouts.names():
        doc.layouts.delete("Layout1")
    doc.set_modelspace_vport(height=PH * 25 * 2.4, center=(2 * (PW + GAP) * 25, -PH * 25))
    path = os.path.join(OUT_DIR, fname)
    doc.saveas(path)
    chk = ezdxf.readfile(path)
    aud = chk.audit()
    kinds = {}
    for e in chk.modelspace():
        kinds[e.dxftype()] = kinds.get(e.dxftype(), 0) + 1
    print("%s: %d KB, sheets %d, layouts %s, audit errors %d, fixes %d, %s"
          % (fname, os.path.getsize(path) // 1024, len(placed), len(chk.layouts.names()) - 1, len(aud.errors), len(aud.fixes), kinds))
    return placed


if __name__ == "__main__":
    print("checked against the SketchUp sheets:", check_against_sk(), "values")
    os.makedirs(OUT_DIR, exist_ok=True)
    allkeys = [sh[0] for sh in SHEETS]
    import json
    placed = build(allkeys, "furniture-all-drawings.dxf", "הרהיט: מקרן נסתר ומסך יורד")
    json.dump(placed, open(os.path.join(OUT_DIR, "_sheets.json"), "w"))
    build([sh[0] for sh in SHEETS if sh[1] == "plans"], "furniture-1-plans.dxf", "תוכניות הרהיט")
    build([sh[0] for sh in SHEETS if sh[1] == "elev"], "furniture-2-elevations.dxf", "חזיתות הרהיט")
    build([sh[0] for sh in SHEETS if sh[1] == "sect"], "furniture-3-sections.dxf", "חתכי הרהיט")
