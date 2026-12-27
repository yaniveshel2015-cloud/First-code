"""Parents' shower room - 3D model, realistic renders (Cycles) and GLB export for the web walk-through.

Run with a Python that has the `bpy` module (pip install bpy):

    python build_scene.py                       # export viewer/assets/model.glb + render every view
    python build_scene.py --views 01,03         # render selected views only
    python build_scene.py --preview             # quick half-size, low-sample renders
    python build_scene.py --no-render --bake    # export the GLB with baked lighting (lightmap.jpg, env.jpg)

All dimensions are metres.  x = west -> east, y = south (door) -> north (window), z = up.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEX = os.path.join(ROOT, 'textures')
OUT = os.path.join(ROOT, 'viewer', 'renders')
ARGS = sys.argv[1:]


def arg(flag, default=None, cast=float):
    return cast(ARGS[ARGS.index(flag) + 1]) if flag in ARGS else default


SAMPLES = arg('--samples', None, int)
SCALE = arg('--scale', None, float)

# ----------------------------------------------------------------------------- dimensions
W, D, H = 2.50, 1.80, 2.50          # room: width (x), depth (y), height   [estimated from the photos]
BOX_W, BOX_D, BOX_H = 0.90, 0.20, 1.20   # Geberit box: 80-90 wide, 20 deep, 120 high (carpenter's sketch)
CAB_H = 1.30                        # cabinet above the cistern: 130 = 30 niche + 90 doors + 10 header
SH = 0.90                           # corner shower 90 x 90 (north-west corner)
GLASS_H = 2.00
WIN = dict(x0=1.00, x1=1.95, z0=1.00, z1=2.12, depth=0.13)     # window in the north wall
SWIN = dict(x0=0.24, x1=0.64, z0=1.00, z1=2.12, depth=0.13)    # narrow window in the south wall, next to the cabinet
NICHE = dict(x0=0.45, x1=0.75, z0=1.15, z1=1.60, depth=0.10)   # shower niche in the north wall
DOOR = dict(x0=1.20, x1=2.00, z1=2.05)                          # entrance in the south wall
VAN = dict(y0=0.79, y1=1.79, depth=0.47, z0=0.20, z1=0.85)      # vanity 100 x 47 x 65 (30 + 35 drawers)
VX0 = W - VAN['depth']
TILE = 2.40                         # tile atlas covers 2.4 x 2.4 m (60 x 120 tiles)
PANEL = 0.018                       # veneer board thickness

# ----------------------------------------------------------------------------- scene reset
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
COL = scene.collection


def srgb(hexstr, a=1.0):
    h = hexstr.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, a)


# ----------------------------------------------------------------------------- materials
def principled(name, color=None, tex=None, rough=0.5, metal=0.0, bump=None, bump_strength=0.25,
               emission=None, emission_strength=0.0, coat=0.0, sheen=0.0, spec=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    if color is not None:
        b.inputs['Base Color'].default_value = color
        m.diffuse_color = color
    if tex:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(os.path.join(TEX, tex), check_existing=True)
        nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if bump:
        t2 = nt.nodes.new('ShaderNodeTexImage')
        t2.image = bpy.data.images.load(os.path.join(TEX, bump), check_existing=True)
        t2.image.colorspace_settings.name = 'Non-Color'
        bn = nt.nodes.new('ShaderNodeBump')
        bn.inputs['Strength'].default_value = bump_strength
        bn.inputs['Distance'].default_value = 0.002
        nt.links.new(t2.outputs['Color'], bn.inputs['Height'])
        nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.05
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen
    if spec is not None:
        b.inputs['Specular IOR Level'].default_value = spec
    if emission is not None:
        b.inputs['Emission Color'].default_value = emission
        b.inputs['Emission Strength'].default_value = emission_strength
    return m


def glass_material(name):
    """Clear tempered glass. Shadow rays pass straight through so the shower is lit normally."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    glass = nt.nodes.new('ShaderNodeBsdfGlass')
    glass.inputs['Color'].default_value = (0.93, 0.975, 0.96, 1)
    glass.inputs['Roughness'].default_value = 0.0
    glass.inputs['IOR'].default_value = 1.5
    transp = nt.nodes.new('ShaderNodeBsdfTransparent')
    transp.inputs['Color'].default_value = (0.95, 0.985, 0.97, 1)
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs['Fac'])
    nt.links.new(glass.outputs['BSDF'], mix.inputs[1])
    nt.links.new(transp.outputs['BSDF'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
    m.diffuse_color = (0.8, 0.95, 0.9, 0.25)
    return m


M = {}
M['wall'] = principled('wall_tile', tex='wall_marble.jpg', rough=0.24, bump='wall_marble_bump.png', bump_strength=0.35)
M['floor'] = principled('floor_tile', tex='floor_cliff.jpg', rough=0.62, bump='floor_cliff_bump.png', bump_strength=0.3)
M['ceiling'] = principled('ceiling_paint', color=srgb('#F4F2EE'), rough=0.9)
M['wood'] = principled('veneer_34', tex='wood_34.jpg', rough=0.42, bump='wood_34_bump.png', bump_strength=0.12)
M['front'] = principled('front_042', color=srgb('#C9C7BB'), rough=0.38)
M['rose'] = principled('rose_gold', color=srgb('#CC9279'), rough=0.26, metal=1.0)
M['tap'] = principled('rose_gold_polished', color=srgb('#CE957B'), rough=0.16, metal=1.0)   # taps + shower set
M['chrome'] = principled('chrome', color=(0.88, 0.89, 0.90, 1), rough=0.07, metal=1.0)
M['steel'] = principled('brushed_steel', color=(0.62, 0.63, 0.64, 1), rough=0.32, metal=1.0)
M['ceramic'] = principled('ceramic_white', color=srgb('#F3F2EE'), rough=0.08, coat=0.6)
M['corian'] = principled('corian_white', color=srgb('#F1F0EC'), rough=0.33)
M['glass'] = glass_material('shower_glass')
M['mirror'] = principled('mirror', color=(0.93, 0.94, 0.94, 1), rough=0.015, metal=1.0)
M['frame'] = principled('window_frame_dark_grey', color=srgb('#3B4045'), rough=0.42, metal=0.35)
M['winglass'] = principled('window_glass_frosted', color=(0.9, 0.93, 0.95, 1), rough=0.3,
                           emission=(0.86, 0.93, 1.0, 1), emission_strength=1.7)
M['door'] = principled('door_white', color=srgb('#EFEDE8'), rough=0.45)
M['led'] = principled('led_warm', color=(0, 0, 0, 1), emission=(1.0, 0.78, 0.55, 1), emission_strength=4.5)
M['spot'] = principled('spot_light', color=(0, 0, 0, 1), emission=(1.0, 0.92, 0.80, 1), emission_strength=9.0)
M['white_plastic'] = principled('white_plastic', color=srgb('#F2F2F0'), rough=0.3)
M['spot_body'] = principled('spot_body_white', color=srgb('#F4F4F2'), rough=0.5)
M['rubber'] = principled('dark_rubber', color=srgb('#202224'), rough=0.6)
M['towel_white'] = principled('towel_white', color=srgb('#EEEAE2'), rough=1.0, sheen=0.6)
M['towel_sage'] = principled('towel_sage', color=srgb('#A9AE98'), rough=1.0, sheen=0.6)
M['bottle_amber'] = principled('bottle_amber', color=srgb('#8A5A2B'), rough=0.2, coat=0.5)
M['bottle_cream'] = principled('bottle_cream', color=srgb('#E7E0D2'), rough=0.35)
M['bottle_green'] = principled('bottle_green', color=srgb('#7F8C74'), rough=0.3)
M['plant'] = principled('plant_green', color=srgb('#4F6B3A'), rough=0.6)
M['pot'] = principled('pot_clay', color=srgb('#C8B8A2'), rough=0.7)
M['paper'] = principled('paper_white', color=srgb('#F6F5F2'), rough=0.95)


# ----------------------------------------------------------------------------- mesh helpers
def finish(name, bm, mat, smooth=False, sharp_angle=None):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
        if sharp_angle is not None:
            me.set_sharp_from_angle(angle=math.radians(sharp_angle))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    return ob


def box_uv(bm, size=(1.0, 1.0), rot=False, offset=(0.0, 0.0)):
    """World-scale box projection. size = real-world size (m) covered by the texture."""
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            if ax == 2:
                a, b = c.x, c.y
            elif ax == 0:
                a, b = c.y, c.z
            else:
                a, b = c.x, c.z
            if rot:
                a, b = b, a
            l[uv].uv = (a / size[0] + offset[0], b / size[1] + offset[1])


WOOD = (0.60, 1.20)     # wood texture covers 60 x 120 cm, grain along V


def box(name, a, b, mat, bevel=0.0, uvsize=(1.0, 1.0), uvrot=False, uvoff=(0.0, 0.0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((a[0] + (v.co.x + 0.5) * (b[0] - a[0]),
                       a[1] + (v.co.y + 0.5) * (b[1] - a[1]),
                       a[2] + (v.co.z + 0.5) * (b[2] - a[2])))
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=0.5, affect='EDGES')
    bm.normal_update()
    box_uv(bm, uvsize, uvrot, uvoff)
    return finish(name, bm, mat)


def cyl(name, p0, p1, r, mat, r2=None, segs=32, cap=True):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs, radius1=r,
                          radius2=r if r2 is None else r2, depth=d.length)
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ rot, verts=bm.verts)
    bm.normal_update()
    box_uv(bm)
    return finish(name, bm, mat, smooth=True, sharp_angle=50)


def ellipsoid(name, c, r, mat, segs=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=segs // 2, radius=1.0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*r, 1.0)), verts=bm.verts)
    bm.normal_update()
    box_uv(bm)
    return finish(name, bm, mat, smooth=True)


def lathe(name, centre, profile, mat, segs=40):
    """Surface of revolution around the vertical axis through centre = (x, y); profile = [(radius, z), ...]."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-9:
            rings.append([bm.verts.new((centre[0], centre[1], z))])
        else:
            rings.append([bm.verts.new((centre[0] + r * math.cos(2 * math.pi * i / segs),
                                        centre[1] + r * math.sin(2 * math.pi * i / segs), z)) for i in range(segs)])
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs
            if len(a) == 1:
                bm.faces.new([a[0], b[i], b[j]])
            elif len(b) == 1:
                bm.faces.new([a[i], a[j], b[0]])
            else:
                bm.faces.new([a[i], a[j], b[j], b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    return finish(name, bm, mat, smooth=True, sharp_angle=40)


def quad_plane(name, pts, mat, uvs=None, normal=None):
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if normal is not None and f.normal.dot(Vector(normal)) < 0:
        f.normal_flip()
    uv = bm.loops.layers.uv.verify()
    if uvs:
        m = {v: u for v, u in zip(vs, uvs)}
        for l in f.loops:
            l[uv].uv = m[l.vert]
    return finish(name, bm, mat)


def wall(name, origin, uaxis, inward, u_range, z_range, uvfun, holes=()):
    """Single-sided wall facing `inward`, optionally with rectangular holes.
    holes: (u0, u1, z0, z1, depth, closed_back). Reveals are extruded away from the room."""
    origin, uaxis, inward = Vector(origin), Vector(uaxis), Vector(inward)
    us = sorted({u_range[0], u_range[1], *[h[0] for h in holes], *[h[1] for h in holes]})
    zs = sorted({z_range[0], z_range[1], *[h[2] for h in holes], *[h[3] for h in holes]})
    bm = bmesh.new()
    uv = bm.loops.layers.uv.verify()

    def P(u, z, d=0.0):
        return origin + uaxis * u + Vector((0, 0, z)) - inward * d

    def face(pts, uvs, n):
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.normal_update()
        if f.normal.dot(n) < 0:
            f.normal_flip()
        m = {v: t for v, t in zip(vs, uvs)}
        for l in f.loops:
            l[uv].uv = m[l.vert]

    for i in range(len(us) - 1):
        for j in range(len(zs) - 1):
            u0, u1, z0, z1 = us[i], us[i + 1], zs[j], zs[j + 1]
            uc, zc = (u0 + u1) / 2, (z0 + z1) / 2
            if any(h[0] < uc < h[1] and h[2] < zc < h[3] for h in holes):
                continue
            face([P(u0, z0), P(u1, z0), P(u1, z1), P(u0, z1)],
                 [uvfun(u0, z0), uvfun(u1, z0), uvfun(u1, z1), uvfun(u0, z1)], inward)
    up = Vector((0, 0, 1))
    for (u0, u1, z0, z1, d, closed) in holes:
        face([P(u0, z0), P(u0, z1), P(u0, z1, d), P(u0, z0, d)],
             [uvfun(u0, z0), uvfun(u0, z1), uvfun(u0 - d, z1), uvfun(u0 - d, z0)], uaxis)
        face([P(u1, z0), P(u1, z1), P(u1, z1, d), P(u1, z0, d)],
             [uvfun(u1, z0), uvfun(u1, z1), uvfun(u1 + d, z1), uvfun(u1 + d, z0)], -uaxis)
        face([P(u0, z0), P(u1, z0), P(u1, z0, d), P(u0, z0, d)],
             [uvfun(u0, z0), uvfun(u1, z0), uvfun(u1, z0 - d), uvfun(u0, z0 - d)], up)
        face([P(u0, z1), P(u1, z1), P(u1, z1, d), P(u0, z1, d)],
             [uvfun(u0, z1), uvfun(u1, z1), uvfun(u1, z1 + d), uvfun(u0, z1 + d)], -up)
        if closed:
            face([P(u0, z0, d), P(u1, z0, d), P(u1, z1, d), P(u0, z1, d)],
                 [uvfun(u0, z0), uvfun(u1, z0), uvfun(u1, z1), uvfun(u0, z1)], inward)
    return finish(name, bm, M['wall'])


def fluted_front(name, a, b, normal_axis, sign, pitch=0.025, groove=0.004, relief=0.004):
    """Lacquered front with vertical grooves ("pattern 109"). a/b = min/max corners,
    normal_axis = 0 (faces +-x) or 1 (faces +-y); sign = direction the front faces."""
    lo, hi = list(a), list(b)
    back_lo, back_hi = list(lo), list(hi)
    if sign > 0:
        back_hi[normal_axis] -= relief
    else:
        back_lo[normal_axis] += relief
    box(name + '_base', back_lo, back_hi, M['front'])
    objs = []
    wa = 1 - normal_axis                                   # axis running along the width
    width = hi[wa] - lo[wa]
    n = max(1, round(width / pitch))
    p = width / n
    for i in range(n):
        s_lo, s_hi = list(lo), list(hi)
        s_lo[wa] = lo[wa] + i * p + (groove / 2 if i > 0 else 0)
        s_hi[wa] = lo[wa] + (i + 1) * p - (groove / 2 if i < n - 1 else 0)
        if sign > 0:
            s_lo[normal_axis] = hi[normal_axis] - relief - 0.0005
        else:
            s_hi[normal_axis] = lo[normal_axis] + relief + 0.0005
        objs.append(box(f'{name}_slat{i:02d}', s_lo, s_hi, M['front'], bevel=0.0012))
    ob = join(objs, name)
    # drop the hidden back faces of the slats (they touch the base panel)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    back = [f for f in bm.faces if f.normal[normal_axis] * sign < -0.9]
    bmesh.ops.delete(bm, geom=back, context='FACES')
    bm.to_mesh(ob.data)
    bm.free()
    ob['front_axis'] = wa
    return ob


def join(objs, name):
    """Merge objects into one mesh (keeps materials)."""
    bm = bmesh.new()
    mats = []
    for o in objs:
        base = len(bm.faces)
        tmp = bmesh.new()
        tmp.from_mesh(o.data)
        bmesh.ops.transform(tmp, matrix=o.matrix_world, verts=tmp.verts)
        me_tmp = bpy.data.meshes.new('tmp')
        tmp.to_mesh(me_tmp)
        tmp.free()
        for mt in o.data.materials:
            if mt not in mats:
                mats.append(mt)
        remap = [mats.index(mt) for mt in o.data.materials]
        bm.from_mesh(me_tmp)
        bm.faces.ensure_lookup_table()
        for f in bm.faces[base:]:
            f.material_index = remap[f.material_index] if remap else 0
        bpy.data.meshes.remove(me_tmp)
        smooth_src = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(smooth_src)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for mt in mats:
        me.materials.append(mt)
    ob = bpy.data.objects.new(name, me)
    COL.objects.link(ob)
    return ob


def tab_pull(name, centre, width, axis, out_sign, lip=-1, proj=0.028):
    """'Riding' edge pull (rose gold no. 302): a flat tab over the door edge with a small finger lip.
    axis = axis along the handle width (0 = x, 1 = y); the tab projects along the other horizontal axis."""
    c = Vector(centre)
    oa = 1 - axis
    lo, hi = [0, 0, 0], [0, 0, 0]
    lo[axis], hi[axis] = c[axis] - width / 2, c[axis] + width / 2
    a0, a1 = sorted((c[oa] - out_sign * 0.012, c[oa] + out_sign * proj))
    lo[oa], hi[oa] = a0, a1
    lo[2], hi[2] = c.z - 0.0015, c.z + 0.0015
    o1 = box(name + '_tab', lo, hi, M['rose'], bevel=0.0006)
    l_lo, l_hi = list(lo), list(hi)
    e0, e1 = sorted((c[oa] + out_sign * (proj - 0.003), c[oa] + out_sign * proj))
    l_lo[oa], l_hi[oa] = e0, e1
    l_lo[2], l_hi[2] = sorted((c.z, c.z + lip * 0.012))
    o2 = box(name + '_lip', l_lo, l_hi, M['rose'], bevel=0.0006)
    return join([o1, o2], name)


# ----------------------------------------------------------------------------- room shell
def build_shell():
    T = TILE
    # floor: 60 x 120 tiles, long side east-west, joints centred on the room
    quad_plane('floor', [(0, 0, 0), (W, 0, 0), (W, D, 0), (0, D, 0)], M['floor'],
               uvs=[((x - 0.65) / T, y / T) for x, y in ((0, 0), (W, 0), (W, D), (0, D))], normal=(0, 0, 1))
    quad_plane('ceiling', [(0, 0, H), (W, 0, H), (W, D, H), (0, D, H)], M['ceiling'], normal=(0, 0, -1))
    # north wall (window + shower niche)
    wall('wall_north', (0, D, 0), (1, 0, 0), (0, -1, 0), (0, W), (0, H),
         lambda u, z: ((u - 0.65) / T, z / T),
         holes=[(NICHE['x0'], NICHE['x1'], NICHE['z0'], NICHE['z1'], NICHE['depth'], True),
                (WIN['x0'], WIN['x1'], WIN['z0'], WIN['z1'], WIN['depth'], False)])
    # west wall - only the shower part is visible, the rest is behind the box and the cabinet
    wall('wall_west', (0, 0, 0), (0, 1, 0), (1, 0, 0), (BOX_W, D), (0, H),
         lambda u, z: ((D - u) / T, z / T + 0.5))
    wall('wall_east', (W, 0, 0), (0, 1, 0), (-1, 0, 0), (0, D), (0, H),
         lambda u, z: ((u - 0.6) / T + 0.5, z / T + 0.25))
    wall('wall_south', (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, W), (0, H),
         lambda u, z: ((u - 0.65) / T + 0.5, z / T + 0.75),
         holes=[(SWIN['x0'], SWIN['x1'], SWIN['z0'], SWIN['z1'], SWIN['depth'], False),
                (DOOR['x0'], DOOR['x1'], 0.0, DOOR['z1'], 0.10, False)])
    # Geberit box (tiled): front and the side that faces the shower
    wall('box_front', (BOX_D, 0, 0), (0, 1, 0), (1, 0, 0), (0, BOX_W), (0, BOX_H),
         lambda u, z: ((u + 0.15) / T + 0.5, z / T + 0.25))
    wall('box_side', (0, BOX_W, 0), (1, 0, 0), (0, 1, 0), (0, BOX_D), (0, BOX_H),
         lambda u, z: ((u + 0.35) / T, z / T + 0.5))


def build_window(name, win, wall_y, out, split=0.5):
    """Dark grey window with two sashes and frosted glass, set back in its reveal.
    wall_y = y of the wall face, out = +1 if the outside is towards +y (north wall), -1 for the south wall."""
    x0, x1, z0, z1 = win['x0'], win['x1'], win['z0'], win['z1']
    fr = 0.045

    def fbox(nm, xa, xb, da, db, za, zb, bevel):           # da / db = depth behind the wall face
        ya, yb = sorted((wall_y + out * da, wall_y + out * db))
        return box(nm, (xa, ya, za), (xb, yb, zb), M['frame'], bevel=bevel)

    df = 0.055                         # frame front face (set back in the reveal)
    parts = [fbox('wf_l', x0, x0 + fr, df, df + 0.07, z0, z1, 0.002),
             fbox('wf_r', x1 - fr, x1, df, df + 0.07, z0, z1, 0.002),
             fbox('wf_b', x0 + fr, x1 - fr, df, df + 0.07, z0, z0 + fr, 0.002),
             fbox('wf_t', x0 + fr, x1 - fr, df, df + 0.07, z1 - fr, z1, 0.002)]
    zm = z0 + (z1 - z0) * split
    sa = 0.038
    for k, (za, zb, do) in enumerate(((z0 + fr, zm + 0.02, 0.008), (zm - 0.02, z1 - fr, 0.032))):
        xa, xb = x0 + fr, x1 - fr
        da, db = df + do, df + do + 0.024
        parts.append(fbox(f'ws{k}_l', xa, xa + sa, da, db, za, zb, 0.0015))
        parts.append(fbox(f'ws{k}_r', xb - sa, xb, da, db, za, zb, 0.0015))
        parts.append(fbox(f'ws{k}_b', xa + sa, xb - sa, da, db, za, za + sa, 0.0015))
        parts.append(fbox(f'ws{k}_t', xa + sa, xb - sa, da, db, zb - sa, zb, 0.0015))
        yg = wall_y + out * (da + 0.012)
        quad_plane(f'{name}_glass_{k}', [(xa + sa, yg, za + sa), (xb - sa, yg, za + sa),
                                         (xb - sa, yg, zb - sa), (xa + sa, yg, zb - sa)],
                   M['winglass'], normal=(0, -out, 0))
    # latch on the lower sash
    lw = min(0.05, (x1 - x0) * 0.16)
    parts.append(fbox('w_latch', (x0 + x1) / 2 - lw, (x0 + x1) / 2 + lw, df - 0.004, df + 0.012, zm - 0.012, zm + 0.012, 0.003))
    join(parts, f'{name}_frame')
    # blocker behind the window so no stray light enters
    yb = wall_y + out * win['depth']
    quad_plane(f'{name}_back', [(x0, yb, z0), (x1, yb, z0), (x1, yb, z1), (x0, yb, z1)],
               M['winglass'], normal=(0, -out, 0))


def build_door():
    x0, x1, z1 = DOOR['x0'], DOOR['x1'], DOOR['z1']
    parts = [box('df_l', (x0, -0.10, 0), (x0 + 0.05, 0.0, z1), M['door'], bevel=0.002),
             box('df_r', (x1 - 0.05, -0.10, 0), (x1, 0.0, z1), M['door'], bevel=0.002),
             box('df_t', (x0 + 0.05, -0.10, z1 - 0.05), (x1 - 0.05, 0.0, z1), M['door'], bevel=0.002)]
    join(parts, 'door_frame')
    box('door_leaf', (x0 + 0.05, -0.075, 0.005), (x1 - 0.05, -0.035, z1 - 0.05), M['door'], bevel=0.002)
    hx = x0 + 0.12
    parts = [cyl('dh_rose', (hx, -0.035, 1.02), (hx, -0.025, 1.02), 0.026, M['steel']),
             cyl('dh_neck', (hx, -0.03, 1.02), (hx, 0.015, 1.02), 0.009, M['steel']),
             cyl('dh_lever', (hx - 0.008, 0.015, 1.02), (hx + 0.12, 0.015, 1.02), 0.009, M['steel'])]
    join(parts, 'door_handle')


# ----------------------------------------------------------------------------- toilet + cabinet
def d_outline(L, Wd, n, x_off=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        ex = 1.0 if c > 0 else 0.42
        x = L / 2 + (L / 2) * math.copysign(abs(c) ** ex, c)
        y = (Wd / 2) * math.copysign(abs(s) ** 0.86, s)
        pts.append((x + x_off, y))
    return pts


def build_toilet():
    yc, xw = BOX_W / 2, BOX_D
    n = 28
    rings = [  # z, length, width
        (0.085, 0.20, 0.18), (0.095, 0.30, 0.25), (0.15, 0.415, 0.31), (0.25, 0.50, 0.345),
        (0.345, 0.535, 0.36), (0.395, 0.54, 0.362), (0.405, 0.54, 0.362)]
    bm = bmesh.new()
    loops = []
    for z, L, Wd in rings:
        loops.append([bm.verts.new((xw + x, yc + y, z)) for x, y in d_outline(L, Wd, n)])
    for a, b in zip(loops[:-1], loops[1:]):
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bm.faces.new(list(reversed(loops[0])))
    inner = [bm.verts.new((xw + x, yc + y, 0.405)) for x, y in d_outline(0.50, 0.32, n, 0.02)]
    for i in range(n):
        bm.faces.new([loops[-1][i], loops[-1][(i + 1) % n], inner[(i + 1) % n], inner[i]])
    bm.faces.new(inner)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    bowl = finish('toilet_bowl', bm, M['ceramic'], smooth=True)
    bowl.modifiers.new('sub', 'SUBSURF').levels = 2
    bowl.modifiers['sub'].render_levels = 2

    bm = bmesh.new()
    lid_rings = [(0.408, 0.435, 0.352), (0.412, 0.445, 0.366), (0.428, 0.445, 0.366), (0.434, 0.43, 0.35)]
    loops = [[bm.verts.new((xw + x, yc + y, z)) for x, y in d_outline(L, Wd, n, 0.545 - L)] for z, L, Wd in lid_rings]
    for a, b in zip(loops[:-1], loops[1:]):
        for i in range(n):
            bm.faces.new([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]])
    bm.faces.new(list(reversed(loops[0])))
    bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    lid = finish('toilet_seat', bm, M['white_plastic'], smooth=True)
    lid.modifiers.new('sub', 'SUBSURF').levels = 2
    lid.modifiers['sub'].render_levels = 2
    box('toilet_hinge', (xw + 0.035, yc - 0.10, 0.405), (xw + 0.105, yc + 0.10, 0.428), M['white_plastic'], bevel=0.006)

    # flush plate (two round buttons)
    pz, pw, ph = 1.00, 0.246, 0.164
    parts = [box('fp_plate', (xw, yc - pw / 2, pz - ph / 2), (xw + 0.011, yc + pw / 2, pz + ph / 2), M['white_plastic'], bevel=0.003)]
    for dy, r in ((-0.045, 0.034), (0.052, 0.024)):
        parts.append(cyl(f'fp_ring{r}', (xw + 0.011, yc + dy, pz), (xw + 0.0135, yc + dy, pz), r + 0.004, M['chrome']))
        parts.append(cyl(f'fp_btn{r}', (xw + 0.011, yc + dy, pz), (xw + 0.0155, yc + dy, pz), r, M['white_plastic']))
    join(parts, 'flush_plate')

    # paper holder on the south wall
    # (the wall mount is its own object: seen from behind, through the cut-away wall, it is only a dark disc)
    join([cyl('ph_rose', (0.62, 0.0, 0.72), (0.62, 0.012, 0.72), 0.022, M['chrome']),
          cyl('ph_arm', (0.62, 0.0, 0.72), (0.62, 0.075, 0.72), 0.007, M['chrome'])], 'paper_mount')
    cyl('paper_holder', (0.62, 0.068, 0.72), (0.50, 0.068, 0.72), 0.007, M['chrome'])
    cyl('paper_roll', (0.595, 0.068, 0.72), (0.485, 0.068, 0.72), 0.052, M['paper'])
    cyl('paper_core', (0.4845, 0.068, 0.72), (0.4855, 0.068, 0.72), 0.02, M['pot'])


def build_cabinet():
    z0 = BOX_H
    z_shelf = z0 + 0.30          # 30 cm open niche
    z_doors = z0 + 1.20          # 90 cm doors
    z1 = z0 + CAB_H              # 10 cm header up to the ceiling
    d, w, p = BOX_D, BOX_W, PANEL
    parts = [
        box('cab_side_s', (0, 0, z0), (d, p, z1), M['wood'], bevel=0.001, uvsize=WOOD),
        box('cab_side_n', (0, w - p, z0), (d, w, z1), M['wood'], bevel=0.001, uvsize=WOOD),
        box('cab_bottom', (0, p, z0), (d, w - p, z0 + p), M['wood'], bevel=0.001, uvsize=WOOD, uvrot=True),
        box('cab_shelf', (0, p, z_shelf - p), (d, w - p, z_shelf), M['wood'], bevel=0.001, uvsize=WOOD, uvrot=True),
        box('cab_back', (0, p, z0 + p), (0.012, w - p, z_shelf - p), M['wood'], uvsize=WOOD),
        box('cab_header', (0.0, p, z_doors), (d, w - p, z1), M['wood'], bevel=0.001, uvsize=WOOD, uvrot=True, uvoff=(0.3, 0.2)),
        box('cab_inner', (0.0, p, z_shelf), (d - 0.024, w - p, z_doors), M['wood'], uvsize=WOOD),
    ]
    join(parts, 'cabinet_frame')
    gap = 0.003
    dw = (w - 2 * p - 3 * gap) / 2
    for k in range(2):
        ya = p + gap + k * (dw + gap)
        fluted_front(f'cabinet_door_{k}', (d - 0.020, ya, z_shelf + 0.005), (d, ya + dw, z_doors - gap), 0, +1)
    # riding handles on the bottom edge of the doors, next to the centre seam (reached from the open niche)
    for k, s in enumerate((-1, 1)):
        tab_pull(f'cabinet_handle_{k}', (d, w / 2 + s * 0.062, z_shelf + 0.0035), 0.10, 1, +1, lip=-1)

    # niche styling: rolled towels + a small plant
    zb = z0 + p
    for i, (yy, zz, mat) in enumerate(((0.16, 0.052, 'towel_white'), (0.27, 0.052, 'towel_sage'), (0.215, 0.146, 'towel_white'))):
        o = cyl(f'towel_roll_{i}', (0.035, yy, zb + zz), (0.185, yy, zb + zz), 0.052, M[mat], segs=24)
    cyl('pot', (0.10, 0.66, zb), (0.10, 0.66, zb + 0.085), 0.042, M['pot'], r2=0.05)
    for i, (dx, dy, dz, r) in enumerate(((0, 0, 0.13, 0.05), (0.02, 0.03, 0.17, 0.035), (-0.015, -0.03, 0.165, 0.035), (0.0, 0.005, 0.2, 0.028))):
        ellipsoid(f'plant_{i}', (0.10 + dx, 0.66 + dy, zb + dz), (r, r, r * 1.15), M['plant'], segs=16)


# ----------------------------------------------------------------------------- shower
def build_shower():
    g = 0.008
    # fixed side panel (from the box / cabinet corner) and fixed front return
    box('glass_side', (BOX_D, SH, 0.0), (SH, SH + g, GLASS_H), M['glass'], bevel=0.001)
    box('glass_front_fixed', (SH - g, SH + g, 0.0), (SH, SH + 0.27, GLASS_H), M['glass'], bevel=0.001)
    box('glass_door', (SH - g, SH + 0.275, 0.012), (SH, D - 0.006, GLASS_H - 0.03), M['glass'], bevel=0.001)
    parts = [box('sh_channel', (BOX_D, SH - 0.002, 0.0), (BOX_D + 0.012, SH + g + 0.002, GLASS_H), M['chrome'], bevel=0.001),
             box('sh_floor_side', (BOX_D, SH - 0.002, 0.0), (SH, SH + g + 0.002, 0.010), M['chrome'], bevel=0.001),
             box('sh_floor_front', (SH - g - 0.002, SH + g, 0.0), (SH + 0.002, SH + 0.27, 0.010), M['chrome'], bevel=0.001)]
    # support bar along the top of the front, corner to the north wall
    parts.append(cyl('sh_bar', (SH - g / 2, SH, GLASS_H + 0.012), (SH - g / 2, D, GLASS_H + 0.012), 0.008, M['chrome']))
    parts.append(box('sh_bar_clamp', (SH - 0.022, SH - 0.005, GLASS_H - 0.03), (SH + 0.014, SH + 0.04, GLASS_H + 0.024), M['chrome'], bevel=0.002))
    for z in (0.30, 1.68):                                  # wall hinges of the door
        parts.append(box(f'sh_hinge{z}', (SH - 0.024, D - 0.062, z - 0.045), (SH + 0.016, D, z + 0.045), M['chrome'], bevel=0.003))
    yh = SH + 0.34                                          # door handle (both sides)
    for sx in (-1, 1):
        xh = SH - g / 2 + sx * 0.036
        parts.append(cyl(f'sh_handle{sx}', (xh, yh, 0.92), (xh, yh, 1.22), 0.008, M['chrome']))
        for z in (0.95, 1.19):
            parts.append(cyl(f'sh_hpost{sx}{z}', (SH - g / 2, yh, z), (xh, yh, z), 0.006, M['chrome']))
    join(parts, 'shower_hardware')

    # fittings on the west wall, centred on the shower
    yc = SH + (D - SH) / 2
    parts = [box('mix_plate', (0, yc - 0.07, 1.02), (0.008, yc + 0.07, 1.22), M['tap'], bevel=0.004),
             cyl('mix_knob', (0.008, yc, 1.16), (0.05, yc, 1.16), 0.026, M['tap']),
             cyl('mix_lever', (0.04, yc, 1.16), (0.04, yc, 1.215), 0.006, M['tap']),
             cyl('mix_div', (0.008, yc, 1.065), (0.036, yc, 1.065), 0.016, M['tap'])]
    # rain head on a wall arm
    parts += [cyl('rain_rose', (0, yc, 2.14), (0.012, yc, 2.14), 0.03, M['tap']),
              cyl('rain_arm', (0, yc, 2.14), (0.40, yc, 2.14), 0.011, M['tap']),
              cyl('rain_drop', (0.40, yc, 2.151), (0.40, yc, 2.095), 0.011, M['tap']),
              cyl('rain_head', (0.40, yc, 2.095), (0.40, yc, 2.083), 0.125, M['tap'], segs=48)]
    # hand shower: outlet elbow + holder + hose
    yh2 = yc + 0.27
    parts += [cyl('hs_rose', (0, yh2, 1.02), (0.012, yh2, 1.02), 0.026, M['tap']),
              cyl('hs_elbow', (0, yh2, 1.02), (0.035, yh2, 1.02), 0.011, M['tap']),
              cyl('hs_holder', (0, yh2, 1.42), (0.045, yh2, 1.42), 0.013, M['tap']),
              cyl('hs_handle', (0.05, yh2, 1.37), (0.075, yh2, 1.56), 0.011, M['tap']),
              cyl('hs_head', (0.072, yh2, 1.565), (0.105, yh2, 1.555), 0.04, M['tap'])]
    join(parts, 'shower_fittings')
    # hose
    cu = bpy.data.curves.new('hose', 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = 0.0055
    cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER')
    pts = [(0.035, yh2, 1.02), (0.075, yh2 - 0.04, 0.62), (0.085, yh2 - 0.01, 1.05), (0.052, yh2, 1.375)]
    sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    ho = bpy.data.objects.new('shower_hose', cu)
    COL.objects.link(ho)
    cu.materials.append(M['tap'])
    # linear drain along the north wall
    box('shower_drain', (0.12, D - 0.11, 0.0), (0.78, D - 0.04, 0.003), M['steel'], bevel=0.0008)
    # bottles in the niche
    zb, yb = NICHE['z0'], D + 0.055
    for i, (x, r, hgt, mat) in enumerate(((0.515, 0.03, 0.19, 'bottle_amber'), (0.60, 0.034, 0.16, 'bottle_cream'), (0.685, 0.027, 0.21, 'bottle_green'))):
        cyl(f'bottle_{i}', (x, yb, zb), (x, yb, zb + hgt), r, M[mat])
        cyl(f'bottle_cap_{i}', (x, yb, zb + hgt), (x, yb, zb + hgt + 0.035), r * 0.45, M['rubber'] if i != 1 else M['rose'])


# ----------------------------------------------------------------------------- vanity
def build_vanity():
    y0, y1, z0, z1 = VAN['y0'], VAN['y1'], VAN['z0'], VAN['z1']
    p = PANEL
    x0 = VX0
    parts = [
        box('van_side_s', (x0, y0, z0), (W, y0 + p, z1), M['wood'], bevel=0.001, uvsize=WOOD),
        box('van_side_n', (x0, y1 - p, z0), (W, y1, z1), M['wood'], bevel=0.001, uvsize=WOOD),
        box('van_bottom', (x0, y0 + p, z0), (W, y1 - p, z0 + p), M['wood'], bevel=0.001, uvsize=WOOD, uvrot=True),
        box('van_inner', (x0 + 0.024, y0 + p, z0 + p), (W, y1 - p, z1 - 0.14), M['wood'], uvsize=WOOD),
    ]
    join(parts, 'vanity_body')
    gap = 0.004
    zmid = z0 + 0.35                       # lower drawer 35, upper drawer 30
    fronts = ((z0 + p + gap, zmid - gap / 2), (zmid + gap / 2, z1 - 0.006))
    yc = (y0 + y1) / 2
    for k, (za, zb) in enumerate(fronts):
        fluted_front(f'vanity_drawer_{k}', (x0, y0 + p + gap, za), (x0 + 0.020, y1 - p - gap, zb), 0, -1)
        tab_pull(f'vanity_handle_{k}', (x0, yc, zb + 0.0018), 0.24, 1, -1, lip=-1)

    # white Corian top with an integrated oval basin
    zt, th = z1, 0.016
    xa, xb = x0 - 0.006, W
    cx, cy = x0 + 0.245, yc
    ax, ay = 0.155, 0.27
    n = 64
    bm = bmesh.new()
    outer, inner = [], []
    for i in range(n):
        t = 2 * math.pi * i / n
        c, s = math.cos(t), math.sin(t)
        k = 1.0 / max(abs(c), abs(s))                       # project the ring on the rectangle
        ox = (xa + xb) / 2 + c * k * (xb - xa) / 2
        oy = (y0 + y1) / 2 + s * k * (y1 - y0) / 2
        outer.append(bm.verts.new((ox, oy, zt + th)))
        inner.append(bm.verts.new((cx + ax * c, cy + ay * s, zt + th)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([outer[i], outer[j], inner[j], inner[i]])
    prof = [(0.985, 0.006), (0.93, 0.03), (0.82, 0.065), (0.62, 0.095), (0.36, 0.112), (0.12, 0.118)]
    prev = inner
    for sc, dp in prof:
        ring = [bm.verts.new((cx + ax * sc * math.cos(2 * math.pi * i / n), cy + ay * sc * math.sin(2 * math.pi * i / n), zt + th - dp))
                for i in range(n)]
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

    # wall-mounted mixer: spout + separate lever
    zf = 1.06
    parts = [cyl('tap_rose', (W, cy - 0.07, zf), (W - 0.010, cy - 0.07, zf), 0.03, M['tap']),
             cyl('tap_spout', (W, cy - 0.07, zf), (W - 0.20, cy - 0.07, zf), 0.0115, M['tap']),
             cyl('tap_tip', (W - 0.195, cy - 0.07, zf + 0.0115), (W - 0.195, cy - 0.07, zf - 0.022), 0.0115, M['tap']),
             cyl('tap_rose2', (W, cy + 0.08, zf), (W - 0.010, cy + 0.08, zf), 0.03, M['tap']),
             cyl('tap_body', (W, cy + 0.08, zf), (W - 0.055, cy + 0.08, zf), 0.02, M['tap']),
             cyl('tap_lever', (W - 0.045, cy + 0.08, zf), (W - 0.045, cy + 0.08, zf + 0.075), 0.006, M['tap'])]
    join(parts, 'vanity_tap')

    # floating oval mirror, 100 cm wide, with a warm halo behind it
    mz, ry, rz = 1.57, 0.50, 0.30
    mx = W - 0.038
    for nm, x, sc, mat in (('mirror', mx, 1.0, M['mirror']), ('mirror_led', mx + 0.018, 0.93, M['led'])):
        bm = bmesh.new()
        vs = [bm.verts.new((x, cy + ry * sc * math.cos(2 * math.pi * i / 96), mz + rz * sc * math.sin(2 * math.pi * i / 96))) for i in range(96)]
        f = bm.faces.new(vs)
        f.normal_update()
        want = Vector((-1, 0, 0)) if nm == 'mirror' else Vector((1, 0, 0))
        if f.normal.dot(want) < 0:
            f.normal_flip()
        if nm == 'mirror':
            r = bmesh.ops.extrude_face_region(bm, geom=[f])
            bmesh.ops.translate(bm, vec=(0.006, 0, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        box_uv(bm)
        finish(nm, bm, mat)
    bm = bmesh.new()                                         # opaque backing that carries the mirror
    vs = [bm.verts.new((mx + 0.006, cy + ry * 0.86 * math.cos(2 * math.pi * i / 64), mz + rz * 0.80 * math.sin(2 * math.pi * i / 64))) for i in range(64)]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0.032, 0, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    box_uv(bm)
    finish('mirror_back', bm, M['rubber'])

    # soap dispenser + tumbler on the top
    sx, sy, zt2 = W - 0.075, y0 + 0.14, zt + th
    cyl('soap_body', (sx, sy, zt2), (sx, sy, zt2 + 0.13), 0.032, M['bottle_amber'])
    parts = [cyl('soap_neck', (sx, sy, zt2 + 0.13), (sx, sy, zt2 + 0.165), 0.008, M['rose']),
             cyl('soap_spout', (sx, sy, zt2 + 0.16), (sx - 0.045, sy, zt2 + 0.16), 0.005, M['rose'])]
    join(parts, 'soap_pump')
    cyl('tumbler', (sx + 0.005, sy + 0.10, zt2), (sx + 0.005, sy + 0.10, zt2 + 0.095), 0.034, M['pot'], r2=0.037)

    # towel on a rail, east wall next to the door
    parts = [cyl('rail_bar', (W - 0.07, 0.14, 1.05), (W - 0.07, 0.64, 1.05), 0.008, M['chrome'])]
    for y in (0.16, 0.62):
        parts.append(cyl(f'rail_post{y}', (W, y, 1.05), (W - 0.07, y, 1.05), 0.007, M['chrome']))
        parts.append(cyl(f'rail_rose{y}', (W, y, 1.05), (W - 0.008, y, 1.05), 0.02, M['chrome']))
    join(parts, 'towel_rail')
    parts = [box('tw_front', (W - 0.092, 0.22, 0.52), (W - 0.08, 0.56, 1.06), M['towel_sage'], bevel=0.004),
             box('tw_back', (W - 0.062, 0.22, 0.68), (W - 0.05, 0.56, 1.06), M['towel_sage'], bevel=0.004),
             cyl('tw_top', (W - 0.07, 0.22, 1.052), (W - 0.07, 0.56, 1.052), 0.021, M['towel_sage'], segs=20)]
    join(parts, 'towel')


# ----------------------------------------------------------------------------- lights
SPOTS = [(0.48, 1.36), (0.70, 0.45), (1.50, 0.95), (2.02, 1.29)]


SPOT_R, SPOT_H = 0.045, 0.09        # surface-mounted downlight: short white cylinder, 9 cm across and 9 cm high


def build_lights(preview=False, spots=None, windows=None, ceiling=None):
    """Ceiling downlights, daylight behind the windows and the world.
    windows: (lamp name, window dict, y of the lamp, tilt in degrees: 90 = shines towards -y, -90 = towards +y)."""
    spots = SPOTS if spots is None else spots
    if windows is None:
        windows = (('daylight', WIN, D + 0.03, 90), ('daylight_south', SWIN, -0.03, -90))
    top = H if ceiling is None else ceiling
    zb = top - SPOT_H                                        # underside of the cylinders
    for i, (x, y) in enumerate(spots):
        # housing with a small recess in the underside for the lamp
        lathe(f'spot_trim_{i}', (x, y), [(SPOT_R, top), (SPOT_R, zb), (SPOT_R - 0.006, zb),
                                         (SPOT_R - 0.006, zb + 0.014), (0.0, zb + 0.014)], M['spot_body'])
        cyl(f'spot_lamp_{i}', (x, y, zb + 0.012), (x, y, zb + 0.0135), SPOT_R - 0.009, M['spot'], cap=True)
        ld = bpy.data.lights.new(f'spot_{i}', 'SPOT')
        ld.energy = 85
        ld.spot_size = math.radians(118)
        ld.spot_blend = 0.75
        ld.shadow_soft_size = 0.035
        ld.color = (1.0, 0.90, 0.78)
        lo = bpy.data.objects.new(f'spot_{i}', ld)
        lo.location = (x, y, zb - 0.006)
        COL.objects.link(lo)
    # daylight through the frosted windows (same brightness per area for both)
    for nm, win, y, tilt in windows:
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.shape = 'RECTANGLE'
        ld.size = win['x1'] - win['x0'] - 0.16
        ld.size_y = win['z1'] - win['z0'] - 0.16
        ld.energy = 72 * ld.size * ld.size_y
        ld.color = (0.90, 0.95, 1.0)
        lo = bpy.data.objects.new(nm, ld)
        lo.location = ((win['x0'] + win['x1']) / 2, y, (win['z0'] + win['z1']) / 2)
        lo.rotation_euler = (math.radians(tilt), 0, 0)       # emit into the room
        COL.objects.link(lo)
    world = bpy.data.worlds.new('world')
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    bg.inputs['Color'].default_value = (0.5, 0.5, 0.5, 1)
    bg.inputs['Strength'].default_value = 0.45
    # the camera sees a clean light backdrop (cut-away views); lighting only gets the dim ambient
    bg2 = nt.nodes.new('ShaderNodeBackground')
    bg2.inputs['Color'].default_value = (0.84, 0.83, 0.80, 1)
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs['Fac'])
    nt.links.new(bg.outputs['Background'], mix.inputs[1])
    nt.links.new(bg2.outputs['Background'], mix.inputs[2])
    nt.links.new(mix.outputs['Shader'], nt.nodes['World Output'].inputs['Surface'])
    scene.world = world


# ----------------------------------------------------------------------------- cameras / render
# everything that belongs to the south wall: hidden together when a camera looks in from that side
SOUTH = ['wall_south', 'door_frame', 'door_leaf', 'door_handle', 'paper_mount',
         'south_window_frame', 'south_window_glass_0', 'south_window_glass_1', 'south_window_back']
VIEWS = {
    # name: (location, target, lens mm, (res_x, res_y), [objects hidden from the camera])
    '01_entrance':        ((1.36, -1.14, 1.40), (1.36, 1.80, 1.22), 18.0, (1440, 1080), SOUTH),
    '02_toilet_cabinet':  ((2.40, 1.02, 1.36), (0.0, 0.44, 1.25), 23.0, (1080, 1440), []),
    '03_vanity':          ((0.80, 0.22, 1.40), (2.5, 1.30, 1.10), 20.0, (1440, 1080), []),
    '04_shower':          ((2.30, 0.30, 1.45), (0.25, 1.62, 1.12), 18.0, (1080, 1440), []),
    '05_cabinet_detail':  ((1.30, 0.62, 1.72), (0.0, 0.47, 1.78), 30.0, (1080, 1440), []),
    '06_vanity_detail':   ((1.25, 0.62, 1.25), (2.5, 1.32, 0.86), 30.0, (1440, 1080), []),
    '07_overview':        ((2.75, -1.95, 4.25), (1.20, 0.95, 0.55), 32.0, (1440, 1080), ['ceiling', 'wall_east'] + SOUTH + [f'spot_trim_{i}' for i in range(4)] + [f'spot_lamp_{i}' for i in range(4)]),
    '08_toilet_window':   ((1.34, 1.10, 1.45), (0.26, 0.0, 1.30), 18.0, (1080, 1440), []),
}


def setup_render(preview):
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.device = 'CPU'
    c.samples = SAMPLES or (48 if preview else 144)
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.05 if preview else 0.02
    c.use_denoising = True
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
    except Exception as e:
        print('denoiser:', e)
    c.max_bounces = 10
    c.diffuse_bounces = 5
    c.glossy_bounces = 6
    c.transmission_bounces = 10
    c.transparent_max_bounces = 10
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 8.0
    scene.render.threads_mode = 'AUTO'
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e:
        print('look:', e)
    scene.view_settings.exposure = -0.3
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 93
    scene.render.film_transparent = False


CUT_LAMPS = {'daylight_south': 'wall_south'}     # window lamp -> the wall it shines through


def render_views(names, preview, views=None, out=None, cut_lamps=None):
    """Render the named views. Views whose name contains 'overview' or 'plan' look down into the room."""
    views = VIEWS if views is None else views
    out = OUT if out is None else out
    cut_lamps = CUT_LAMPS if cut_lamps is None else cut_lamps
    os.makedirs(out, exist_ok=True)
    for name in names:
        loc, tgt, lens, res, hidden = views[name]
        from_above = 'overview' in name or 'plan' in name
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.clip_start = 0.02
        cam = bpy.data.objects.new(name, cd)
        COL.objects.link(cam)
        loc_v, tgt_v = Vector(loc), Vector(tgt)
        level = tgt_v if from_above else Vector((tgt_v.x, tgt_v.y, loc_v.z))
        cam.location = loc_v
        cam.rotation_euler = (level - loc_v).to_track_quat('-Z', 'Y').to_euler()
        if not from_above:
            # keep verticals vertical: level camera, lens shift towards the target height
            dist = (Vector((tgt_v.x, tgt_v.y, 0)) - Vector((loc_v.x, loc_v.y, 0))).length
            aspect = res[1] / res[0]
            shift = (tgt_v.z - loc_v.z) / dist * lens / 36.0
            cd.shift_y = shift if aspect <= 1 else shift
        scene.camera = cam
        scale = SCALE or (0.5 if preview else 1.0)
        scene.render.resolution_x, scene.render.resolution_y = int(res[0] * scale), int(res[1] * scale)
        scene.render.resolution_percentage = 100
        for o in bpy.data.objects:
            # cut-away walls: invisible to the camera and to shadow rays, so the cut faces are not black
            o.visible_camera = o.visible_shadow = o.name not in hidden
        # the lamp panel behind a window must not float in the air when its wall is cut away
        for lamp, its_wall in cut_lamps.items():
            bpy.data.objects[lamp].visible_camera = its_wall not in hidden
        fill = None
        if 'overview' in name:
            # faces that touched the removed walls get no light at all: a soft light from the camera's
            # direction shows them as what they are (cabinet side, back of the vanity) instead of black
            ld = bpy.data.lights.new('fill', 'SUN')
            ld.energy = 1.5
            ld.angle = math.radians(25)
            fill = bpy.data.objects.new('fill', ld)
            COL.objects.link(fill)
            fill.rotation_euler = cam.rotation_euler
            fill.visible_glossy = False
        scene.render.filepath = os.path.join(out, ('preview_' if preview else '') + name + '.jpg')
        bpy.ops.render.render(write_still=True)
        if fill:
            bpy.data.objects.remove(fill)
        print('rendered', scene.render.filepath, flush=True)
    for o in bpy.data.objects:
        o.visible_camera = o.visible_shadow = True


def export_glb(path):
    for o in list(bpy.data.objects):
        o.select_set(o.type in ('MESH', 'CURVE'))
    # the height maps behind the Bump nodes would be exported as if they were normal maps: unplug them
    unplugged = []
    for m in bpy.data.materials:
        if not m.node_tree:
            continue
        for link in list(m.node_tree.links):
            if link.from_node.type == 'BUMP':
                unplugged.append((m.node_tree, link.from_socket, link.to_socket))
                m.node_tree.links.remove(link)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True, export_cameras=False, export_lights=False,
                              export_image_format='JPEG', export_jpeg_quality=88)
    for tree, a, b in unplugged:
        tree.links.new(a, b)
    print('exported', path, os.path.getsize(path) // 1024, 'KiB')


# ----------------------------------------------------------------------------- baked lighting for the web model
BAKE_OBJS = ['floor', 'ceiling', 'wall_north', 'wall_west', 'wall_east', 'wall_south', 'box_front', 'box_side',
             'cabinet_frame', 'cabinet_door_0', 'cabinet_door_1', 'vanity_body', 'vanity_drawer_0', 'vanity_drawer_1',
             'vanity_top', 'toilet_bowl', 'toilet_seat', 'toilet_hinge', 'flush_plate', 'door_frame', 'door_leaf',
             'towel', 'towel_roll_0', 'towel_roll_1', 'towel_roll_2', 'paper_roll', 'window_frame', 'south_window_frame']


def apply_modifiers():
    dg = bpy.context.evaluated_depsgraph_get()
    for o in list(bpy.data.objects):
        if o.type == 'MESH' and o.modifiers:
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            o.modifiers.clear()
            o.data = me
        elif o.type == 'CURVE':
            me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
            for p in me.polygons:
                p.use_smooth = True
            mo = bpy.data.objects.new(o.name + '_mesh', me)
            COL.objects.link(mo)
            bpy.data.objects.remove(o)


def bake_lightmap(path, size=2048, samples=96, names=None):
    """Bake Cycles direct + indirect diffuse lighting into one atlas (second UV set 'LM')."""
    import numpy as np
    objs = [bpy.data.objects[n] for n in (names or BAKE_OBJS)]
    fronts = [o for o in objs if 'front_axis' in o]
    others = [o for o in objs if 'front_axis' not in o]
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        lm = o.data.uv_layers.new(name='LM')
        o.data.uv_layers.active = lm
    # fluted fronts: project every slat straight onto the front plane, so its thin side faces
    # borrow the lighting of the face instead of needing sub-texel islands of their own
    for o in fronts:
        wa = o['front_axis']
        lm = o.data.uv_layers['LM']
        for loop in o.data.loops:
            co = o.data.vertices[loop.vertex_index].co
            lm.data[loop.index].uv = (co[wa], co.z)
    for o in others:
        o.select_set(True)
    bpy.context.view_layer.objects.active = others[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.003, area_weight=0.0)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:
        o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=0.003)
    bpy.ops.object.mode_set(mode='OBJECT')

    img = bpy.data.images.new('lightmap', size, size, alpha=False, float_buffer=True)
    mats = {m for o in objs for m in o.data.materials}
    for m in mats:
        node = m.node_tree.nodes.new('ShaderNodeTexImage')
        node.name = 'BAKE'
        node.image = img
        m.node_tree.nodes.active = node
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 8
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.cycles.sample_clamp_indirect = 8.0
    bk = scene.render.bake
    bk.use_pass_direct, bk.use_pass_indirect, bk.use_pass_color = True, True, False
    bk.margin = 0          # several objects share the atlas: Blender's margin would bleed across islands
    bk.use_clear = True
    bpy.ops.object.bake(type='DIFFUSE')
    px = np.array(img.pixels[:], dtype=np.float32).reshape(size, size, 4)[::-1, :, :3]
    scale = 4.0                                    # stored value = radiance / scale (keeps the bright spots)
    enc = np.clip(px / scale, 0, 1)
    enc = np.where(enc <= 0.0031308, enc * 12.92, 1.055 * np.power(enc, 1 / 2.4) - 0.055)
    import cv2
    out = (enc[:, :, ::-1] * 255 + 0.5).astype(np.uint8)
    valid = (px.max(2) > 1e-4).astype(np.float32)
    out = cv2.fastNlMeansDenoisingColored(out, None, 9, 9, 5, 15).astype(np.float32)
    # dilate every island into the empty space around it (our own margin), then smooth inside islands
    filled, mask = out * valid[..., None], valid.copy()
    for _ in range(10):
        num = cv2.blur(filled, (3, 3))
        den = cv2.blur(mask, (3, 3))
        grow = (mask < 0.5) & (den > 1e-3)
        filled[grow] = (num / np.maximum(den, 1e-3)[..., None])[grow]
        mask[grow] = 1.0
    num = cv2.GaussianBlur(filled * mask[..., None], (0, 0), 1.3)
    den = cv2.GaussianBlur(mask, (0, 0), 1.3)[..., None]
    out = np.where(mask[..., None] > 0, num / np.maximum(den, 1e-3), 0)
    cv2.imwrite(path, np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90])
    for m in mats:
        m.node_tree.nodes.remove(m.node_tree.nodes['BAKE'])
    print('lightmap', path, 'max', float(px.max()), 'p99', float(np.percentile(px, 99)), flush=True)


def render_env(path, size=1024, samples=48, loc=(1.42, 0.78, 1.35)):
    """Small equirectangular panorama from the middle of the room, used for reflections in the web model."""
    cd = bpy.data.cameras.new('env')
    cd.type = 'PANO'
    cd.panorama_type = 'EQUIRECTANGULAR'
    cam = bpy.data.objects.new('env', cd)
    cam.location = loc
    cam.rotation_euler = (math.radians(90), 0, math.radians(-90))    # image centre looks east (+x)
    COL.objects.link(cam)
    scene.camera = cam
    setup_render(True)
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = size, size // 2
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print('env', path, flush=True)


# ----------------------------------------------------------------------------- main
if __name__ == '__main__':
    preview = '--preview' in ARGS
    build_shell()
    build_window('window', WIN, D, +1)
    build_window('south_window', SWIN, 0.0, -1, split=0.47)
    build_door()
    build_toilet()
    build_cabinet()
    build_shower()
    build_vanity()
    build_lights(preview)
    apply_modifiers()
    viewer = os.path.join(ROOT, 'viewer', 'assets')
    os.makedirs(viewer, exist_ok=True)
    if '--bake' in ARGS:
        bake_lightmap(os.path.join(viewer, 'lightmap.jpg'), samples=arg('--bake-samples', 96, int))
        render_env(os.path.join(viewer, 'env.jpg'))
    if '--save-blend' in ARGS:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'parents_shower.blend'))
    if '--no-glb' not in ARGS:
        export_glb(os.path.join(viewer, 'model.glb'))
    if '--no-render' not in ARGS:
        setup_render(preview)
        names = list(VIEWS)
        if '--views' in ARGS:
            want = ARGS[ARGS.index('--views') + 1].split(',')
            names = [n for n in names if any(w in n for w in want)]
        render_views(names, preview)
