"""Kids' shower room - 3D model, realistic renders (Cycles) and GLB export for the web walk-through.

Helpers, materials and the render / bake pipeline come from ../../parents-shower/scripts/build_scene.py.

    python build_kids_scene.py --preview              # quick half-size renders of every view
    python build_kids_scene.py --views 02,05          # final renders of selected views
    python build_kids_scene.py --no-render --bake     # export the web model with baked lighting

All dimensions are metres.  x = cabinet wall -> door wall, y = window wall -> vanity wall, z = up.
For short names the window wall is called "south", so: west = tall cabinet + laundry-shaft box,
north = vanity, east = entrance door + shower.  Labels only, not real compass directions.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(ROOT), 'parents-shower', 'scripts'))
import build_scene as B                                                                    # noqa: E402
from build_scene import (bpy, bmesh, math, Vector, M, COL, ARGS, arg, WOOD, PANEL, TILE,   # noqa: E402
                         box, cyl, ellipsoid, quad_plane, wall, fluted_front, join, tab_pull, finish, box_uv)

OUT = os.path.join(ROOT, 'viewer', 'renders')

# ----------------------------------------------------------------------------- dimensions
W, D, H = 2.45, 2.65, 2.50          # room: x, y, height   [estimated from the site photos]
CAB = dict(y0=0.01, y1=0.71, depth=0.20, z0=0.30, z1=2.40)     # tall cabinet 70 x 210 x 20, hung 30 cm (sketch)
BOX = dict(y0=0.725, y1=1.645, depth=0.54, h=0.74)             # low laundry-shaft box on the west wall
SLAB = dict(depth=0.56, th=0.016)                               # extra Corian slab 92 x 56 that closes its top
WIN = dict(x0=0.25, x1=1.45, z0=0.96, z1=2.01, depth=0.13)      # sliding window in the south wall
DOOR = dict(y0=1.80, y1=2.60, z1=2.05)                          # entrance in the east wall, next to the vanity wall
# L-shaped ("ר") wall south of the shower: a wall from the east wall into the room, x0..W by y0..y1,
# and its return towards the window wall, bx..W by 0..y0.  The towel hangs in the corner it forms.
RW = dict(x0=1.40, y0=0.72, y1=0.90, bx=2.08)
XS = W - 0.90                       # shower: against the east wall, between that wall and the entrance door
SHY0, SHY1 = RW['y1'], DOOR['y0'] - 0.02
GLASS_H = 2.00
NICHE = dict(x0=W - 0.59, x1=W - 0.11, z0=1.20, z1=1.60, depth=0.10)   # shower niche, in the L-shaped wall
TALL = dict(x0=0.0, x1=0.40, depth=0.45, z0=0.20, z1=1.50)      # vanity, tall part: niche 35 + drawer 30 + door 65
SINK = dict(x0=0.40, x1=1.30, depth=0.47, z0=0.20, z1=0.85)     # vanity, sink part: drawers 35 + 30
TAP_X = 0.85                        # "tap centre 85" from the left end of the unit
MIRROR = dict(z=1.56, rx=0.40, rz=0.26)                         # floating oval mirror, 80 cm wide


def edge_pull(name, centre, length, out_axis, out_sign, side_axis, side_sign, proj=0.028):
    """'Riding' pull (rose gold no. 302) on the vertical edge of a door.
    centre = point on the front corner of that edge; out_* = direction the front faces,
    side_* = direction from the door towards the gap the plate sits in."""
    c = Vector(centre)
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[out_axis], hi[out_axis] = sorted((c[out_axis] - out_sign * 0.012, c[out_axis] + out_sign * proj))
    lo[side_axis], hi[side_axis] = sorted((c[side_axis], c[side_axis] + side_sign * 0.003))
    lo[2], hi[2] = c.z - length / 2, c.z + length / 2
    o1 = box(name + '_tab', lo, hi, M['rose'], bevel=0.0006)
    l_lo, l_hi = list(lo), list(hi)
    l_lo[out_axis], l_hi[out_axis] = sorted((c[out_axis] + out_sign * (proj - 0.003), c[out_axis] + out_sign * proj))
    l_lo[side_axis], l_hi[side_axis] = sorted((c[side_axis] - side_sign * 0.012, c[side_axis] + side_sign * 0.003))
    o2 = box(name + '_lip', l_lo, l_hi, M['rose'], bevel=0.0006)
    return join([o1, o2], name)


# ----------------------------------------------------------------------------- room shell
def build_shell():
    T = TILE
    quad_plane('floor', [(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)], M['floor'],
               uvs=[((x - 0.025) / T, (y - 0.125) / T) for x, y in ((0, 0), (W, 0), (W, D), (0, D))], normal=(0, 0, 1))
    quad_plane('ceiling', [(0, 0, H), (W, 0, H), (W, D, H), (0, D, H)], M['ceiling'], normal=(0, 0, -1))
    wall('wall_south', (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, W), (0, H),
         lambda u, z: ((u - 0.025) / T, z / T),
         holes=[(WIN['x0'], WIN['x1'], WIN['z0'], WIN['z1'], WIN['depth'], False)])
    wall('wall_north', (0, D, 0), (1, 0, 0), (0, -1, 0), (0, W), (0, H),
         lambda u, z: ((u - 0.025) / T + 0.5, z / T + 0.5))
    wall('wall_west', (0, 0, 0), (0, 1, 0), (1, 0, 0), (0, D), (0, H),
         lambda u, z: ((u - 0.125) / T + 0.25, z / T + 0.25))
    wall('wall_east', (W, 0, 0), (0, 1, 0), (-1, 0, 0), (0, D), (0, H),
         lambda u, z: ((u - 0.125) / T + 0.75, z / T + 0.75),
         holes=[(DOOR['y0'], DOOR['y1'], 0.0, DOOR['z1'], 0.10, False)])
    # L-shaped wall: the face towards the shower carries the niche; its other faces form the towel corner
    x0, ya, yb, bx = RW['x0'], RW['y0'], RW['y1'], RW['bx']
    wall('rwall_north', (0, yb, 0), (1, 0, 0), (0, 1, 0), (x0, W), (0, H),
         lambda u, z: ((u - 0.025) / T + 0.3, z / T + 0.15),
         holes=[(NICHE['x0'], NICHE['x1'], NICHE['z0'], NICHE['z1'], NICHE['depth'], True)])
    wall('rwall_end', (x0, 0, 0), (0, 1, 0), (-1, 0, 0), (ya, yb), (0, H),
         lambda u, z: ((u + 0.4) / T + 0.6, z / T + 0.15))
    wall('rwall_south', (0, ya, 0), (1, 0, 0), (0, -1, 0), (x0, bx), (0, H),
         lambda u, z: ((u - 0.2) / T + 0.6, z / T + 0.65))
    wall('rwall_west', (bx, 0, 0), (0, 1, 0), (-1, 0, 0), (0, ya), (0, H),
         lambda u, z: ((u - 0.125) / T + 0.1, z / T + 0.65))
    # its footprint on the floor: in the web view from above, where near walls are cut away, it shows where the wall stands
    cut = B.principled('plan_wall_cut', color=B.srgb('#8E8D88'), rough=1.0, emission=(0.27, 0.27, 0.26, 1), emission_strength=1.0)
    join([box('rb_0', (x0 + 0.004, ya + 0.004, 0.001), (W - 0.004, yb - 0.004, 0.006), cut),
          box('rb_1', (bx + 0.004, 0.004, 0.001), (W - 0.004, ya + 0.004, 0.006), cut)], 'rwall_base')
    # laundry-shaft box: tiled on three sides, closed on top with the extra Corian slab
    bd, bh, y0, y1 = BOX['depth'], BOX['h'], BOX['y0'], BOX['y1']
    wall('box_front', (bd, 0, 0), (0, 1, 0), (1, 0, 0), (y0, y1), (0, bh),
         lambda u, z: ((u - 0.125) / T + 0.5, z / T + 0.25))
    wall('box_side_n', (0, y1, 0), (1, 0, 0), (0, 1, 0), (0, bd), (0, bh),
         lambda u, z: ((u + 0.3) / T, z / T + 0.5))
    wall('box_side_s', (0, y0, 0), (1, 0, 0), (0, -1, 0), (0, bd), (0, bh),
         lambda u, z: ((u + 0.9) / T, z / T + 0.5))
    box('box_top', (0, y0, bh), (SLAB['depth'], y1, bh + SLAB['th']), M['corian'], bevel=0.003)
    # flush white access door of the water manifold that sits in the front of the box
    box('box_door', (bd, y0 + 0.09, 0.28), (bd + 0.006, y1 - 0.09, 0.62), M['door'], bevel=0.0015)
    # its back, seen only where the west wall is cut away (view from above)
    quad_plane('box_cut', [(0.002, y0, 0), (0.002, y1, 0), (0.002, y1, bh), (0.002, y0, bh)], cut, normal=(-1, 0, 0))


def build_window():
    """Dark grey sliding window, two sashes side by side with frosted glass, set back in its reveal."""
    x0, x1, z0, z1 = WIN['x0'], WIN['x1'], WIN['z0'], WIN['z1']
    fr, sa, df = 0.05, 0.045, 0.045

    def fbox(nm, xa, xb, da, db, za, zb, bevel=0.002):      # da / db = depth behind the wall face
        return box(nm, (xa, -db, za), (xb, -da, zb), M['frame'], bevel=bevel)

    parts = [fbox('wf_l', x0, x0 + fr, df, df + 0.08, z0, z1), fbox('wf_r', x1 - fr, x1, df, df + 0.08, z0, z1),
             fbox('wf_b', x0 + fr, x1 - fr, df, df + 0.08, z0, z0 + fr),
             fbox('wf_t', x0 + fr, x1 - fr, df, df + 0.08, z1 - fr, z1)]
    xm = (x0 + x1) / 2
    za, zb = z0 + fr, z1 - fr
    for k, (xa, xb, do) in enumerate(((x0 + fr, xm + 0.022, 0.040), (xm - 0.022, x1 - fr, 0.008))):
        da, db = df + do, df + do + 0.026
        parts += [fbox(f'ws{k}_l', xa, xa + sa, da, db, za, zb, 0.0015),
                  fbox(f'ws{k}_r', xb - sa, xb, da, db, za, zb, 0.0015),
                  fbox(f'ws{k}_b', xa + sa, xb - sa, da, db, za, za + sa, 0.0015),
                  fbox(f'ws{k}_t', xa + sa, xb - sa, da, db, zb - sa, zb, 0.0015)]
        yg = -(da + 0.013)
        quad_plane(f'window_glass_{k}', [(xa + sa, yg, za + sa), (xb - sa, yg, za + sa),
                                         (xb - sa, yg, zb - sa), (xa + sa, yg, zb - sa)],
                   M['winglass'], normal=(0, 1, 0))
    zc = (z0 + z1) / 2                                       # pull on the meeting stile of the front sash
    parts.append(fbox('w_pull', xm - 0.016, xm - 0.002, df - 0.006, df + 0.010, zc - 0.06, zc + 0.06, 0.003))
    join(parts, 'window_frame')
    yb = -WIN['depth']                                       # blocker behind the window so no stray light enters
    quad_plane('window_back', [(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)], M['winglass'], normal=(0, 1, 0))


def build_door():
    y0, y1, z1 = DOOR['y0'], DOOR['y1'], DOOR['z1']
    parts = [box('df_l', (W, y0, 0), (W + 0.10, y0 + 0.05, z1), M['door'], bevel=0.002),
             box('df_r', (W, y1 - 0.05, 0), (W + 0.10, y1, z1), M['door'], bevel=0.002),
             box('df_t', (W, y0 + 0.05, z1 - 0.05), (W + 0.10, y1 - 0.05, z1), M['door'], bevel=0.002)]
    join(parts, 'door_frame')
    box('door_leaf', (W + 0.035, y0 + 0.05, 0.005), (W + 0.075, y1 - 0.05, z1 - 0.05), M['door'], bevel=0.002)
    hy = y0 + 0.12                                           # hinges on the vanity-wall side
    parts = [cyl('dh_rose', (W + 0.035, hy, 1.02), (W + 0.025, hy, 1.02), 0.026, M['steel']),
             cyl('dh_neck', (W + 0.03, hy, 1.02), (W - 0.015, hy, 1.02), 0.009, M['steel']),
             cyl('dh_lever', (W - 0.015, hy - 0.008, 1.02), (W - 0.015, hy + 0.12, 1.02), 0.009, M['steel'])]
    join(parts, 'door_handle')


# ----------------------------------------------------------------------------- tall cabinet (west wall)
def build_cabinet():
    y0, y1, d, z0, z1 = CAB['y0'], CAB['y1'], CAB['depth'], CAB['z0'], CAB['z1']
    p = PANEL
    zn0, zn1 = z0 + 0.90, z0 + 1.20          # door 90 + open niche 30 + door 90
    wood = dict(bevel=0.001, uvsize=WOOD)
    parts = [
        box('cab_side_s', (0, y0, z0), (d, y0 + p, z1), M['wood'], **wood),
        box('cab_side_n', (0, y1 - p, z0), (d, y1, z1), M['wood'], **wood),
        box('cab_bottom', (0, y0 + p, z0), (d, y1 - p, z0 + p), M['wood'], uvrot=True, **wood),
        box('cab_top', (0, y0 + p, z1 - p), (d, y1 - p, z1), M['wood'], uvrot=True, uvoff=(0.3, 0.2), **wood),
        box('cab_shelf_lo', (0, y0 + p, zn0 - p), (d, y1 - p, zn0), M['wood'], uvrot=True, uvoff=(0.1, 0.4), **wood),
        box('cab_shelf_hi', (0, y0 + p, zn1), (d, y1 - p, zn1 + p), M['wood'], uvrot=True, uvoff=(0.5, 0.1), **wood),
        box('cab_back', (0, y0 + p, zn0), (0.012, y1 - p, zn1), M['wood'], uvsize=WOOD),
        box('cab_inner_lo', (0, y0 + p, z0 + p), (d - 0.024, y1 - p, zn0 - p), M['wood'], uvsize=WOOD),
        box('cab_inner_hi', (0, y0 + p, zn1 + p), (d - 0.024, y1 - p, z1 - p), M['wood'], uvsize=WOOD),
    ]
    join(parts, 'cabinet_frame')
    gap = 0.004
    ya, yb = y0 + p + gap, y1 - p - gap
    for k, (za, zb) in enumerate(((z0 + p + gap, zn0 - p - gap), (zn1 + p + gap, z1 - p - gap))):
        fluted_front(f'cabinet_door_{k}', (d - 0.020, ya, za), (d, yb, zb), 0, +1)
    # riding handles on the right edge of each door, next to the niche (as in the carpenter's sketch)
    edge_pull('cabinet_handle_0', (d, yb, zn0 - p - 0.17), 0.16, 0, +1, 1, +1)
    edge_pull('cabinet_handle_1', (d, yb, zn1 + p + 0.17), 0.16, 0, +1, 1, +1)

    # niche styling: rolled towels + a small plant
    zb = zn0
    for i, (yy, zz, mat) in enumerate(((y0 + 0.13, 0.052, 'towel_white'), (y0 + 0.24, 0.052, 'towel_sage'),
                                       (y0 + 0.185, 0.146, 'towel_white'))):
        cyl(f'towel_roll_{i}', (0.035, yy, zb + zz), (0.185, yy, zb + zz), 0.052, M[mat], segs=24)
    py = y1 - 0.14
    cyl('pot', (0.10, py, zb), (0.10, py, zb + 0.085), 0.042, M['pot'], r2=0.05)
    for i, (dx, dy, dz, r) in enumerate(((0, 0, 0.13, 0.05), (0.02, 0.03, 0.17, 0.035), (-0.015, -0.03, 0.165, 0.035),
                                         (0.0, 0.005, 0.2, 0.028))):
        ellipsoid(f'plant_{i}', (0.10 + dx, py + dy, zb + dz), (r, r, r * 1.15), M['plant'], segs=16)


# ----------------------------------------------------------------------------- shower (east wall, next to the door)
def build_shower():
    g = 0.008
    xs, ya, yb = XS, SHY0, SHY1
    # glass: a fixed panel on the entrance-door side; on the side that faces the room a fixed return at the
    # glass corner and the door, hinged on the L-shaped wall
    box('glass_side', (xs, yb - g, 0.0), (W, yb, GLASS_H), M['glass'], bevel=0.001)
    box('glass_front_fixed', (xs - g, yb - 0.27, 0.0), (xs, yb, GLASS_H), M['glass'], bevel=0.001)
    box('glass_door', (xs - g, ya + 0.006, 0.012), (xs, yb - 0.275, GLASS_H - 0.03), M['glass'], bevel=0.001)
    parts = [box('sh_channel', (W - 0.012, yb - g - 0.002, 0.0), (W, yb + 0.002, GLASS_H), M['chrome'], bevel=0.001),
             box('sh_floor_side', (xs, yb - g - 0.002, 0.0), (W, yb + 0.002, 0.010), M['chrome'], bevel=0.001),
             box('sh_floor_front', (xs - g - 0.002, yb - 0.27, 0.0), (xs + 0.002, yb, 0.010), M['chrome'], bevel=0.001)]
    # support bar along the top of the room side, glass corner to the L-shaped wall
    parts.append(cyl('sh_bar', (xs - g / 2, yb, GLASS_H + 0.012), (xs - g / 2, ya, GLASS_H + 0.012), 0.008, M['chrome']))
    parts.append(box('sh_bar_clamp', (xs - 0.022, yb - 0.04, GLASS_H - 0.03), (xs + 0.014, yb + 0.005, GLASS_H + 0.024),
                     M['chrome'], bevel=0.002))
    for z in (0.30, 1.68):                                  # wall hinges of the door
        parts.append(box(f'sh_hinge{z}', (xs - 0.024, ya, z - 0.045), (xs + 0.016, ya + 0.062, z + 0.045), M['chrome'], bevel=0.003))
    yh = yb - 0.34                                          # door handle (both sides)
    for sx in (-1, 1):
        xh = xs - g / 2 + sx * 0.036
        parts.append(cyl(f'sh_handle{sx}', (xh, yh, 0.92), (xh, yh, 1.22), 0.008, M['chrome']))
        for z in (0.95, 1.19):
            parts.append(cyl(f'sh_hpost{sx}{z}', (xs - g / 2, yh, z), (xh, yh, z), 0.006, M['chrome']))
    join(parts, 'shower_hardware')

    # fittings on the east wall, about 40 cm from the corner (where the pipe stubs are in the site photo)
    yc = ya + 0.40
    parts = [box('mix_plate', (W - 0.008, yc - 0.07, 1.02), (W, yc + 0.07, 1.22), M['tap'], bevel=0.004),
             cyl('mix_knob', (W - 0.008, yc, 1.16), (W - 0.05, yc, 1.16), 0.026, M['tap']),
             cyl('mix_lever', (W - 0.04, yc, 1.16), (W - 0.04, yc, 1.215), 0.006, M['tap']),
             cyl('mix_div', (W - 0.008, yc, 1.065), (W - 0.036, yc, 1.065), 0.016, M['tap'])]
    # rain head on a wall arm
    parts += [cyl('rain_rose', (W, yc, 2.14), (W - 0.012, yc, 2.14), 0.03, M['tap']),
              cyl('rain_arm', (W, yc, 2.14), (W - 0.40, yc, 2.14), 0.011, M['tap']),
              cyl('rain_drop', (W - 0.40, yc, 2.151), (W - 0.40, yc, 2.095), 0.011, M['tap']),
              cyl('rain_head', (W - 0.40, yc, 2.095), (W - 0.40, yc, 2.083), 0.125, M['tap'], segs=48)]
    # hand shower: outlet elbow + holder + hose
    yh2 = yc + 0.27
    parts += [cyl('hs_rose', (W, yh2, 1.02), (W - 0.012, yh2, 1.02), 0.026, M['tap']),
              cyl('hs_elbow', (W, yh2, 1.02), (W - 0.035, yh2, 1.02), 0.011, M['tap']),
              cyl('hs_holder', (W, yh2, 1.42), (W - 0.045, yh2, 1.42), 0.013, M['tap']),
              cyl('hs_handle', (W - 0.05, yh2, 1.37), (W - 0.075, yh2, 1.56), 0.011, M['tap']),
              cyl('hs_head', (W - 0.072, yh2, 1.565), (W - 0.105, yh2, 1.555), 0.04, M['tap'])]
    join(parts, 'shower_fittings')
    cu = bpy.data.curves.new('hose', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.0055
    cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER')
    pts = [(W - 0.035, yh2, 1.02), (W - 0.075, yh2 - 0.04, 0.62), (W - 0.085, yh2 - 0.01, 1.05), (W - 0.052, yh2, 1.375)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, pt in zip(sp.bezier_points, pts):
        bp.co = pt
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ho = bpy.data.objects.new('shower_hose', cu)
    COL.objects.link(ho)
    cu.materials.append(M['tap'])
    # square floor drain
    yd = (ya + yb) / 2
    box('shower_drain', (xs + 0.39, yd - 0.06, 0.0), (xs + 0.51, yd + 0.06, 0.003), M['steel'], bevel=0.0008)
    # bottles in the niche
    zb, yn = NICHE['z0'], ya - 0.055
    for i, (dx, r, hgt, mat) in enumerate(((0.09, 0.03, 0.19, 'bottle_amber'), (0.22, 0.034, 0.16, 'bottle_cream'),
                                           (0.36, 0.027, 0.21, 'bottle_green'))):
        x = NICHE['x0'] + dx
        cyl(f'bottle_{i}', (x, yn, zb), (x, yn, zb + hgt), r, M[mat])
        cyl(f'bottle_cap_{i}', (x, yn, zb + hgt), (x, yn, zb + hgt + 0.035), r * 0.45, M['rubber'] if i != 1 else M['rose'])


# ----------------------------------------------------------------------------- vanity (north wall)
def build_vanity():
    p, gap = PANEL, 0.004
    wood = dict(bevel=0.001, uvsize=WOOD)
    # ---- tall part: open niche 35, drawer 30, door 65
    x0, x1, z0, z1 = TALL['x0'], TALL['x1'], TALL['z0'], TALL['z1']
    yt = D - TALL['depth']
    zn = z0 + 0.35
    zd = zn + 0.30
    parts = [
        box('vt_side_w', (x0, yt, z0), (x0 + p, D, z1), M['wood'], **wood),
        box('vt_side_e', (x1 - p, yt, z0), (x1, D, z1), M['wood'], **wood),
        box('vt_bottom', (x0 + p, yt, z0), (x1 - p, D, z0 + p), M['wood'], uvrot=True, **wood),
        box('vt_top', (x0 + p, yt, z1 - p), (x1 - p, D, z1), M['wood'], uvrot=True, uvoff=(0.3, 0.2), **wood),
        box('vt_shelf', (x0 + p, yt, zn - p), (x1 - p, D, zn), M['wood'], uvrot=True, uvoff=(0.1, 0.4), **wood),
        box('vt_back', (x0 + p, D - 0.012, z0 + p), (x1 - p, D, zn - p), M['wood'], uvsize=WOOD),
        box('vt_inner', (x0 + p, yt + 0.024, zn), (x1 - p, D, z1 - p), M['wood'], uvsize=WOOD),
    ]
    # ---- sink part: two drawers, 35 below and 30 above
    xs0, xs1, zs0, zs1 = SINK['x0'], SINK['x1'], SINK['z0'], SINK['z1']
    ys = D - SINK['depth']
    parts += [
        box('vs_side_w', (xs0, ys, zs0), (xs0 + p, D, zs1), M['wood'], **wood),
        box('vs_side_e', (xs1 - p, ys, zs0), (xs1, D, zs1), M['wood'], **wood),
        box('vs_bottom', (xs0 + p, ys, zs0), (xs1 - p, D, zs0 + p), M['wood'], uvrot=True, **wood),
        box('vs_inner', (xs0 + p, ys + 0.024, zs0 + p), (xs1 - p, D, zs1 - 0.14), M['wood'], uvsize=WOOD),
    ]
    join(parts, 'vanity_body')

    xa, xb = x0 + p + gap, x1 - p - gap
    fluted_front('vanity_tall_drawer', (xa, yt, zn + gap), (xb, yt + 0.020, zd - gap / 2), 1, -1)
    tab_pull('vanity_tall_drawer_handle', ((xa + xb) / 2, yt, zd - gap / 2 + 0.0018), 0.14, 0, -1, lip=-1)
    fluted_front('vanity_tall_door', (xa, yt, zd + gap / 2 + 0.004), (xb, yt + 0.020, z1 - p - gap), 1, -1)
    edge_pull('vanity_tall_door_handle', (xb, yt, zd + 0.24), 0.16, 1, -1, 0, +1)

    zmid = zs0 + 0.35
    xc = (xs0 + xs1) / 2
    for k, (za, zb) in enumerate(((zs0 + p + gap, zmid - gap / 2), (zmid + gap / 2, zs1 - 0.006))):
        fluted_front(f'vanity_drawer_{k}', (xs0 + p + gap, ys, za), (xs1 - p - gap, ys + 0.020, zb), 1, -1)
        tab_pull(f'vanity_handle_{k}', (xc, ys, zb + 0.0018), 0.24, 0, -1, lip=-1)

    # ---- white Corian top, 90 wide, with an integrated oval basin
    zt, th = zs1, 0.016
    ya, yb = ys - 0.006, D
    cx, cy = TAP_X, ys + 0.245
    ax, ay = 0.27, 0.155
    n = 64
    bm = bmesh.new()
    outer, inner = [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        k = 1.0 / max(abs(c), abs(s))                       # project the ring on the rectangle
        outer.append(bm.verts.new(((xs0 + xs1) / 2 + c * k * (xs1 - xs0) / 2, (ya + yb) / 2 + s * k * (yb - ya) / 2, zt + th)))
        inner.append(bm.verts.new((cx + ax * c, cy + ay * s, zt + th)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([outer[i], outer[j], inner[j], inner[i]])
    prof = [(0.985, 0.006), (0.93, 0.03), (0.82, 0.065), (0.62, 0.095), (0.36, 0.112), (0.12, 0.118)]
    prev = inner
    for sc, dp in prof:
        ring = [bm.verts.new((cx + ax * sc * math.cos(2 * math.pi * i / n), cy + ay * sc * math.sin(2 * math.pi * i / n),
                              zt + th - dp)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new([prev[i], prev[j], ring[j], ring[i]])
        prev = ring
    bm.faces.new(prev)
    skirt = [bm.verts.new((v.co.x, v.co.y, zt)) for v in outer]
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([outer[j], outer[i], skirt[i], skirt[j]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    finish('vanity_top', bm, M['corian'], smooth=True, sharp_angle=40)
    cyl('basin_drain', (cx, cy, zt + th - 0.119), (cx, cy, zt + th - 0.114), 0.022, M['tap'])

    # ---- wall-mounted mixer: spout on the tap centre + separate lever
    zf = 1.06
    xl = TAP_X + 0.15
    parts = [cyl('tap_rose', (TAP_X, D, zf), (TAP_X, D - 0.010, zf), 0.03, M['tap']),
             cyl('tap_spout', (TAP_X, D, zf), (TAP_X, D - 0.20, zf), 0.0115, M['tap']),
             cyl('tap_tip', (TAP_X, D - 0.195, zf + 0.0115), (TAP_X, D - 0.195, zf - 0.022), 0.0115, M['tap']),
             cyl('tap_rose2', (xl, D, zf), (xl, D - 0.010, zf), 0.03, M['tap']),
             cyl('tap_body', (xl, D, zf), (xl, D - 0.055, zf), 0.02, M['tap']),
             cyl('tap_lever', (xl, D - 0.045, zf), (xl, D - 0.045, zf + 0.075), 0.006, M['tap'])]
    join(parts, 'vanity_tap')

    # ---- floating oval mirror, 80 cm wide, with a warm halo behind it
    mz, rx, rz = MIRROR['z'], MIRROR['rx'], MIRROR['rz']
    my = D - 0.038

    def oval(y, sx, sz, segs):
        return [(cx + rx * sx * math.cos(2 * math.pi * i / segs), y, mz + rz * sz * math.sin(2 * math.pi * i / segs))
                for i in range(segs)]

    for nm, y, sc, mat in (('mirror', my, 1.0, M['mirror']), ('mirror_led', my + 0.018, 0.93, M['led'])):
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new(v) for v in oval(y, sc, sc, 96)])
        f.normal_update()
        want = Vector((0, -1, 0)) if nm == 'mirror' else Vector((0, 1, 0))
        if f.normal.dot(want) < 0:
            f.normal_flip()
        if nm == 'mirror':
            r = bmesh.ops.extrude_face_region(bm, geom=[f])
            bmesh.ops.translate(bm, vec=(0, 0.006, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        box_uv(bm)
        finish(nm, bm, mat)
    bm = bmesh.new()                                         # opaque backing that carries the mirror
    f = bm.faces.new([bm.verts.new(v) for v in oval(my + 0.006, 0.86, 0.80, 64)])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0.032, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    finish('mirror_back', bm, M['rubber'])

    # ---- on the top: soap dispenser, tumbler with toothbrushes
    sx, sy, zt2 = xs1 - 0.13, D - 0.085, zt + th
    cyl('soap_body', (sx, sy, zt2), (sx, sy, zt2 + 0.13), 0.032, M['bottle_amber'])
    join([cyl('soap_neck', (sx, sy, zt2 + 0.13), (sx, sy, zt2 + 0.165), 0.008, M['rose']),
          cyl('soap_spout', (sx, sy, zt2 + 0.16), (sx, sy - 0.045, zt2 + 0.16), 0.005, M['rose'])], 'soap_pump')
    tx, ty = xs0 + 0.11, D - 0.085
    cyl('tumbler', (tx, ty, zt2), (tx, ty, zt2 + 0.095), 0.034, M['pot'], r2=0.037)
    for i, (dx, dy, mat) in enumerate(((0.018, 0.010, 'bottle_green'), (-0.016, 0.012, 'towel_sage'), (0.004, -0.02, 'bottle_cream'))):
        cyl(f'brush_{i}', (tx - dx * 0.4, ty - dy * 0.4, zt2 + 0.012), (tx + dx * 1.7, ty + dy * 1.7, zt2 + 0.185), 0.0042, M[mat], segs=12)

    # ---- rolled towels in the open niche of the tall part
    zb = z0 + p
    for i, (xx, zz, mat) in enumerate(((x0 + 0.115, 0.055, 'towel_sage'), (x0 + 0.285, 0.055, 'towel_white'),
                                       (x0 + 0.20, 0.153, 'towel_white'))):
        cyl(f'van_towel_{i}', (xx, yt + 0.035, zb + zz), (xx, yt + 0.33, zb + zz), 0.055, M[mat], segs=24)


def build_props():
    # towel on a rail in the corner of the L-shaped wall, on the face that looks into the room
    xw = RW['bx']
    ya, yb = 0.10, RW['y0'] - 0.10
    parts = [cyl('rail_bar', (xw - 0.07, ya, 1.05), (xw - 0.07, yb, 1.05), 0.008, M['chrome'])]
    for y in (ya + 0.02, yb - 0.02):
        parts.append(cyl(f'rail_post{y}', (xw, y, 1.05), (xw - 0.07, y, 1.05), 0.007, M['chrome']))
        parts.append(cyl(f'rail_rose{y}', (xw, y, 1.05), (xw - 0.008, y, 1.05), 0.02, M['chrome']))
    join(parts, 'towel_rail')
    parts = [box('tw_front', (xw - 0.092, ya + 0.07, 0.52), (xw - 0.08, yb - 0.07, 1.06), M['towel_sage'], bevel=0.004),
             box('tw_back', (xw - 0.062, ya + 0.07, 0.68), (xw - 0.05, yb - 0.07, 1.06), M['towel_sage'], bevel=0.004),
             cyl('tw_top', (xw - 0.07, ya + 0.07, 1.052), (xw - 0.07, yb - 0.07, 1.052), 0.021, M['towel_sage'], segs=20)]
    join(parts, 'towel')
    # on the Corian slab of the box: folded towels and a plant
    zt = BOX['h'] + SLAB['th']
    fy = BOX['y0'] + 0.13
    join([box('ft_0', (0.09, fy, zt), (0.39, fy + 0.30, zt + 0.045), M['towel_white'], bevel=0.012),
          box('ft_1', (0.095, fy + 0.005, zt + 0.045), (0.385, fy + 0.295, zt + 0.088), M['towel_sage'], bevel=0.012),
          box('ft_2', (0.10, fy + 0.01, zt + 0.088), (0.38, fy + 0.29, zt + 0.128), M['towel_white'], bevel=0.012)], 'folded_towels')
    px, py = 0.17, BOX['y1'] - 0.17
    cyl('pot_b', (px, py, zt), (px, py, zt + 0.11), 0.052, M['pot'], r2=0.062)
    for i, (dx, dy, dz, r) in enumerate(((0, 0, 0.17, 0.065), (0.03, 0.035, 0.23, 0.045), (-0.02, -0.04, 0.22, 0.045),
                                         (0.0, 0.005, 0.27, 0.036), (-0.035, 0.03, 0.19, 0.04))):
        ellipsoid(f'plant_b_{i}', (px + dx, py + dy, zt + dz), (r, r, r * 1.15), M['plant'], segs=16)


PLAN_CAPS = ['plan_cap_s', 'plan_cap_n', 'plan_cap_w', 'plan_cap_e', 'plan_cap_r0', 'plan_cap_r1']


def build_plan_caps():
    """Renders only: the cut through the walls in grey. In the plan view a band around the room and the top of
    the L-shaped wall (without it the camera above would look at the unlit back of the lintels)."""
    t, z = 0.14, H
    mat = bpy.data.materials['plan_wall_cut']
    box('plan_cap_s', (-t, -t, z), (W + t, 0, z + 0.004), mat)
    box('plan_cap_n', (-t, D, z), (W + t, D + t, z + 0.004), mat)
    box('plan_cap_w', (-t, 0, z), (0, D, z + 0.004), mat)
    box('plan_cap_e', (W, 0, z), (W + t, D, z + 0.004), mat)
    box('plan_cap_r0', (RW['x0'], RW['y0'], z), (W, RW['y1'], z + 0.004), mat)
    box('plan_cap_r1', (RW['bx'], 0, z), (W, RW['y0'], z + 0.004), mat)


# ----------------------------------------------------------------------------- lights / cameras
SPOTS = [(0.75, 0.75), (0.85, 1.95), (1.25, 1.35), (1.95, 2.18), (2.00, 1.34), (1.74, 0.36)]
SPOT_PARTS = [f'spot_{k}_{i}' for i in range(len(SPOTS)) for k in ('trim', 'lamp')]
# everything that belongs to a wall is hidden together with it when a camera looks in from that side
NORTH = ['wall_north', 'mirror', 'mirror_led', 'mirror_back', 'vanity_tap']
WEST = ['wall_west']
VIEWS = {
    # name: (location, target, lens mm, (res_x, res_y), [objects hidden from the camera])
    '01_entrance':       ((2.32, 2.38, 1.45), (0.0, 1.35, 1.10), 16.0, (1440, 1080), []),
    '02_vanity':         ((1.18, 0.60, 1.40), (0.72, 2.65, 1.08), 20.0, (1440, 1080), []),
    '03_tall_cabinet':   ((1.40, 1.12, 1.40), (0.0, 0.40, 1.32), 18.0, (1080, 1440), []),
    '04_shower':         ((0.64, 1.93, 1.45), (2.25, 1.28, 1.15), 17.0, (1080, 1440), []),
    '05_vanity_detail':  ((1.30, 1.50, 1.30), (0.42, 2.65, 0.95), 28.0, (1080, 1440), []),
    '06_box_window':     ((1.50, 2.30, 1.45), (0.25, 0.85, 1.05), 20.0, (1080, 1440), []),
    # cut-away from above the vanity corner: only from this side the L-shaped wall does not stand in front of the shower
    '07_overview':       ((-1.75, D + 2.0, 4.7), (1.40, 1.20, 0.75), 37.0, (1440, 1080), ['ceiling'] + SPOT_PARTS + NORTH + WEST),
    '08_plan':           ((W / 2, D / 2 - 0.15, 12.0), (W / 2, D / 2, 0.0), 85.0, (1440, 1080), ['ceiling'] + SPOT_PARTS),
    '09_towel_wall':     ((0.50, 0.56, 1.45), (2.08, 0.40, 1.08), 16.0, (1080, 1440), []),
    '10_shower_inside':  ((1.30, 1.28, 1.45), (2.45, 1.32, 1.25), 22.0, (1080, 1440), []),
}
BAKE_OBJS = ['floor', 'ceiling', 'wall_north', 'wall_west', 'wall_east', 'wall_south',
             'rwall_north', 'rwall_end', 'rwall_south', 'rwall_west',
             'box_front', 'box_side_n', 'box_side_s', 'box_top', 'box_door',
             'cabinet_frame', 'cabinet_door_0', 'cabinet_door_1',
             'vanity_body', 'vanity_tall_drawer', 'vanity_tall_door', 'vanity_drawer_0', 'vanity_drawer_1', 'vanity_top',
             'door_frame', 'door_leaf', 'window_frame', 'towel', 'folded_towels',
             'towel_roll_0', 'towel_roll_1', 'towel_roll_2', 'van_towel_0', 'van_towel_1', 'van_towel_2']


# ----------------------------------------------------------------------------- main
if __name__ == '__main__':
    preview = '--preview' in ARGS
    build_shell()
    build_window()
    build_door()
    build_cabinet()
    build_shower()
    build_vanity()
    build_props()
    B.build_lights(preview, spots=SPOTS, windows=(('daylight', WIN, -0.03, -90),), ceiling=H)
    B.apply_modifiers()
    assets = os.path.join(ROOT, 'viewer', 'assets')
    os.makedirs(assets, exist_ok=True)
    if '--bake' in ARGS:
        B.bake_lightmap(os.path.join(assets, 'lightmap.jpg'), samples=arg('--bake-samples', 96, int), names=BAKE_OBJS)
        B.render_env(os.path.join(assets, 'env.jpg'), loc=(1.25, 1.30, 1.35))
    if '--save-blend' in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'kids_shower.blend'))
    if '--no-glb' not in ARGS:
        B.export_glb(os.path.join(assets, 'model.glb'))
    if '--no-render' not in ARGS:
        B.setup_render(preview)
        build_plan_caps()
        for name, view in VIEWS.items():
            if 'plan' not in name:
                view[4].extend(PLAN_CAPS)
        names = list(VIEWS)
        if '--views' in ARGS:
            want = ARGS[ARGS.index('--views') + 1].split(',')
            names = [n for n in names if any(w in n for w in want)]
        B.render_views(names, preview, views=VIEWS, out=OUT, cut_lamps={'daylight': 'wall_south'})
