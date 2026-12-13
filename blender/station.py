import bpy, bmesh, math, random, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
def G(x, y, z): return (x, -z, y)          # game (x, up, z) -> blender
TZ = -249.5                                  # track centre line (game z)

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
MATS = {}
def mat(name, col, rough=.6, metal=0., emit=None, es=3.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = es
    MATS[name] = m; return m
RED = mat('trainred', 0xc81e32, .35); DRED = mat('darkred', 0x8e1424, .4); BLACK = mat('black', 0x1c1c22, .45, .3); GOLD = mat('gold', 0xe2b04e, .3, .8)
CREAM = mat('cream', 0xf6ecd8, .6); WIN = mat('window', 0xffe3a8, .3, emit=0xffc06a, es=2.5); LAMP = mat('lamp', 0xfff2c8, .2, emit=0xffe0a0, es=6)
STONE = mat('stone', 0xc9c3bd, .85); EDGE = mat('edge', 0xf2c84a, .6); BRICK = mat('brick', 0xb0483a, .8); ROOFM = mat('roof', 0x3a3346, .7)
SNOW = mat('snow', 0xf4f7ff, .9); IRON = mat('iron', 0x24453a, .5, .4); STEEL = mat('steel', 0x9aa0a8, .3, .8); WOOD = mat('wood', 0x5a3a26, .85)
GRAVEL = mat('gravel', 0x6b6672, .95); PINE = mat('pine', 0x23704a, .8); BERRY = mat('berry', 0xd1263f, .4); CLOCKF = mat('clockface', 0xfffaf0, .4, emit=0xfff2d0, es=.6)
COAL = mat('coal', 0x18181c, .9)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=False):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def box(sx, sy, sz, loc, m, bev=0., rot=(0, 0, 0)):  # sizes in game axes (x, up, z) ; loc in game coords
    bpy.ops.mesh.primitive_cube_add(size=1, location=G(*loc), rotation=rot); o = bpy.context.object; o.scale = (sx, sz, sy)
    if bev:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 2
    fin(o, m); apply(o); return o
def cylx(r, length, loc, m, v=24, r2=None):   # cylinder along game x
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=length, location=G(*loc), rotation=(0, math.pi / 2, 0))
    else: bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=length, location=G(*loc), rotation=(0, math.pi / 2, 0))
    o = bpy.context.object; fin(o, m, True); apply(o); return o
def cylz(r, length, loc, m, v=20):            # cylinder along game z (wheels/axles)
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=length, location=G(*loc), rotation=(math.pi / 2, 0, 0))
    o = bpy.context.object; fin(o, m, True); apply(o); return o
def cyly(r, length, loc, m, v=16, r2=None):   # vertical
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=length, location=G(*loc))
    else: bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=length, location=G(*loc))
    o = bpy.context.object; fin(o, m, True); apply(o); return o
def sph(r, loc, m, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=r, location=G(*loc)); o = bpy.context.object; o.scale = (sc[0], sc[2], sc[1]); fin(o, m, True); apply(o); return o
def join(name, objs):
    sel(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name; return o
def gable(w, d, h, loc, m, snow=True, along_x=True):  # prism roof; w across ridge, d along ridge
    bm = bmesh.new(); hw, hd = w / 2, d / 2
    if along_x:  # ridge along game x
        pts = [(-hd, -hw, 0), (hd, -hw, 0), (hd, hw, 0), (-hd, hw, 0), (-hd, 0, h), (hd, 0, h)]
    else:
        pts = [(-hw, -hd, 0), (hw, -hd, 0), (hw, hd, 0), (-hw, hd, 0), (0, -hd, h), (0, hd, h)]
    v = [bm.verts.new(p) for p in pts]
    if along_x:
        for f in ((0, 1, 2, 3), (0, 4, 5, 1), (3, 2, 5, 4), (0, 3, 4), (1, 5, 2)): bm.faces.new([v[i] for i in f])
    else:
        for f in ((0, 1, 2, 3), (0, 4, 1), (3, 2, 5), (0, 3, 5, 4), (1, 4, 5, 2)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('roof'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('roof', me); scn.collection.objects.link(o)
    o.location = G(*loc); fin(o, m); apply(o); return o

# ================= TRACK =================
trk = [box(190, .25, 3.2, (0, .12, TZ), GRAVEL)]
for s in (-1, 1):
    trk.append(box(190, .12, .08, (0, .31, TZ + s * .6), STEEL))
    trk.append(box(190, .06, .5, (0, .1, TZ + s * 1.9), SNOW, .02))
for i in range(300):
    x = -95 + i * .634; trk.append(box(.24, .1, 2.0, (x, .25, TZ), WOOD))
    if i % 3 == 0: trk.append(box(.26, .03, 1.6, (x, .31, TZ + random.uniform(-.1, .1)), SNOW))
track = join('track', trk)

# ================= PLATFORM + STATION =================
PZ0, PZ1 = -243.3, -247.6      # platform from village side to track side
pz = (PZ0 + PZ1) / 2; pw = abs(PZ1 - PZ0)
st = [box(34, .45, pw, (2, .225, pz), STONE, .03), box(34, .03, .3, (2, .455, PZ1 + .18), EDGE)]
for k in range(10): st.append(box(random.uniform(1, 2.5), .04, random.uniform(.6, 1.4), (random.uniform(-14, 18), .47, random.uniform(PZ1 + .6, PZ0 - .4)), SNOW, .02))
for s in (-1, 1): st.append(box(1.2, .45, 1.6, (2 + s * 17.6, .225, PZ0 + .2), STONE, .03))  # ramps/steps
# station house (left end)
HX, HW, HD, HH = -10.5, 8.0, 4.0, 3.6
hz = PZ0 - HD / 2 - .2
st += [box(HW, HH, HD, (HX, .45 + HH / 2, hz), BRICK), box(HW + .2, .25, HD + .2, (HX, .45 + HH, hz), CREAM)]
st.append(gable(HD + 1.0, HW + .8, 1.9, (HX, .45 + HH + .12, hz), ROOFM))
st.append(gable(HD + 1.1, HW + .9, 1.95, (HX, .45 + HH + .2, hz), SNOW))  # snow skin
st.append(box(.7, 1.6, .7, (HX + 2.3, .45 + HH + 1.6, hz), BRICK)); st.append(box(.8, .15, .8, (HX + 2.3, .45 + HH + 2.45, hz), SNOW))
for face in (1, -1):        # village side (+z) and track side (-z)
    zf = hz + face * (HD / 2 + .01)
    for wx in (-2.6, 2.6):
        st.append(box(1.3, 1.5, .06, (HX + wx, .45 + 1.9, zf), WIN)); st.append(box(1.5, .12, .14, (HX + wx, .45 + 1.1, zf + face * .05), CREAM))
        st.append(box(1.5, .1, .1, (HX + wx, .45 + 2.7, zf + face * .04), CREAM))
    st.append(box(1.3, 2.3, .08, (HX, .45 + 1.15, zf), mat('door', 0x2e5a44, .6)))
    st.append(box(1.5, .12, .14, (HX, .45 + 2.38, zf + face * .05), CREAM))
    bpy.ops.mesh.primitive_torus_add(major_radius=.32, minor_radius=.08, location=G(HX, .45 + 1.65, zf + face * .08), rotation=(0, 0, 0)); w = bpy.context.object; w.rotation_euler = (0, 0, 0)
    w.rotation_euler = (math.pi / 2 if True else 0, 0, 0); fin(w, PINE, True); apply(w); st.append(w)
    st.append(sph(.08, (HX, .45 + 1.33, zf + face * .12), BERRY))
    # round clock on the gable
    cz = zf + face * .06
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.55, depth=.08, location=G(HX, .45 + HH + .9, cz + face * .25), rotation=(math.pi / 2, 0, 0)); c = bpy.context.object; fin(c, CLOCKF); apply(c); st.append(c)
    bpy.ops.mesh.primitive_torus_add(major_radius=.56, minor_radius=.05, location=G(HX, .45 + HH + .9, cz + face * .29), rotation=(math.pi / 2, 0, 0)); c = bpy.context.object; fin(c, GOLD, True); apply(c); st.append(c)
    st.append(box(.04, .38, .03, (HX, .45 + HH + .9 + .17, cz + face * .31), BLACK)); st.append(box(.28, .04, .03, (HX + .12, .45 + HH + .9, cz + face * .31), BLACK))
# platform canopy
CX0, CX1 = -5.5, 12
for x in [CX0 + i * (CX1 - CX0) / 4 for i in range(5)]:
    st.append(cyly(.09, 3.1, (x, .45 + 1.55, PZ0 - .6), IRON)); st.append(cyly(.09, 3.1, (x, .45 + 1.55, PZ1 + 1.0), IRON))
    st.append(box(.12, .1, pw - 1.4, (x, .45 + 3.1, pz + .2), IRON))
st.append(gable(pw + .6, CX1 - CX0 + .8, .9, ((CX0 + CX1) / 2, .45 + 3.15, pz + .2), mat('canopy', 0x2e5a44, .6)))
st.append(gable(pw + .7, CX1 - CX0 + .9, .95, ((CX0 + CX1) / 2, .45 + 3.22, pz + .2), SNOW))
# ---------- realistic props: cast-iron benches, victorian lamp posts, lush garland, planters, luggage cart, sled ----------
LEATH = mat('leather', 0x7a4a2a, .55); LEATH2 = mat('leather2', 0x2f4f6f, .55); BRASS = mat('brass', 0xd9a944, .28, .85)
OAK = mat('oak', 0x9a6438, .7); PINE2 = mat('pine2', 0x1b5c3c, .85); BOW = mat('bow', 0xc8102e, .45); GLASS = mat('lampglass', 0xfff3d0, .1, emit=0xffd890, es=4)
BARREL = mat('barrel', 0x7a4a26, .8); HOOP = mat('hoop', 0x3a3a40, .4, .7); GIFT1 = mat('gift1', 0x2a7a4a, .5); GIFT2 = mat('gift2', 0xe8344e, .5); GIFT3 = mat('gift3', 0x2a6ab0, .5)
def tube(pts, r, m, res=10):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for q, c in zip(sp.points, pts): q.co = (*G(*c), 1)
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    o = bpy.data.objects.new('t', cu); scn.collection.objects.link(o); sel(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; fin(o, m, True); return o
def arc_pts(cx, cy, z, r, a0, a1, n=10, ax='x'):
    return [(cx + math.cos(a0 + (a1 - a0) * i / n) * r, cy + math.sin(a0 + (a1 - a0) * i / n) * r, z) for i in range(n + 1)]
def bench(bx, bz, face=-1):
    """face=-1: seat faces the track (-z). back on the +z side"""
    y0 = .45; out = []
    for s in (-1, 1):
        x = bx + s * .95
        # cast-iron side: leg, curved back support, armrest with scroll
        out.append(tube([(x, y0, bz + .22), (x, y0 + .42, bz + .2), (x, y0 + .46, bz - .2), (x, y0, bz - .26)], .025, IRON))
        out.append(tube([(x, y0 + .44, bz + .2), (x, y0 + .7, bz + .27), (x, y0 + .95, bz + .32)], .022, IRON))
        out.append(tube([(x, y0 + .64, bz + .25), (x, y0 + .66, bz - .05), (x, y0 + .6, bz - .2)], .02, IRON))
        out.append(tube(arc_pts(0, 0, 0, .06, 0, 5.5, 10) and [(x, y0 + .6 + math.sin(a) * .05, bz - .2 - math.cos(a) * .05 + .05) for a in [i * .55 for i in range(11)]], .016, IRON))
        out.append(sph(.03, (x, y0 + .02, bz + .22), IRON)); out.append(sph(.03, (x, y0 + .02, bz - .26), IRON))
    for k in range(5): out.append(box(2.05, .035, .075, (bx, y0 + .45, bz + .16 - k * .085), OAK, .008))
    for k in range(3): out.append(box(2.05, .09, .03, (bx, y0 + .62 + k * .12, bz + .25 + k * .025), OAK, .008, rot=(-.2, 0, 0)))
    return out
def victorian_lamp(lx, lz):
    y0 = .45; out = []; lit = []
    out += [cyly(.17, .12, (lx, y0 + .06, lz), IRON, 12), cyly(.12, .2, (lx, y0 + .22, lz), IRON, 12, r2=.07)]
    out.append(cyly(.055, 2.6, (lx, y0 + 1.6, lz), IRON, 8, r2=.045))
    for h in (.5, 1.2, 2.6): out.append(cyly(.075, .05, (lx, y0 + h, lz), BRASS, 12))
    out.append(box(.7, .04, .04, (lx, y0 + 2.75, lz), IRON))
    for s in (-1, 1): out.append(tube([(lx + s * .35 + s * math.cos(a) * .06, y0 + 2.7 + math.sin(a) * .06, lz) for a in [i * .6 for i in range(10)]], .012, IRON))
    # lantern: hex glass body with iron ribs, cap and finial
    out.append(cyly(.1, .05, (lx, y0 + 2.92, lz), IRON, 6)); lit.append(cyly(.13, .42, (lx, y0 + 3.15, lz), GLASS, 6, r2=.16))
    for k in range(6):
        a = k / 6 * 6.283; out.append(box(.02, .44, .02, (lx + math.cos(a) * .15, y0 + 3.15, lz + math.sin(a) * .15), IRON))
    out.append(cyly(.2, .2, (lx, y0 + 3.46, lz), IRON, 6, r2=.04)); out.append(sph(.045, (lx, y0 + 3.6, lz), BRASS))
    # wreath with bow on the post
    bpy.ops.mesh.primitive_torus_add(major_radius=.16, minor_radius=.055, major_segments=18, minor_segments=8, location=G(lx, y0 + 1.75, lz + .07), rotation=(math.pi / 2, 0, 0)); w = bpy.context.object; fin(w, PINE2, True); apply(w); out.append(w)
    for s in (-1, 1): out.append(sph(.06, (lx + s * .06, y0 + 1.6, lz + .12), BOW, (1.3, .8, .5)))
    for k in range(6): out.append(sph(.025, (lx + math.cos(k) * .16, y0 + 1.75 + math.sin(k) * .16, lz + .12), BERRY))
    return out, lit
def potted_tree(x, z, h=2.0):
    y0 = .45; out = [cyly(.38, .55, (x, y0 + .275, z), BARREL, 14, r2=.42)]
    for yy in (.12, .45): out.append(cyly(.425, .04, (x, y0 + yy, z), HOOP, 14))
    out.append(cyly(.36, .04, (x, y0 + .56, z), SNOW, 14))
    for k, (r, hh) in enumerate(((.7, .8), (.55, .7), (.38, .6), (.22, .45))):
        yb = y0 + .55 + k * h * .2
        out.append(cyly(r, hh, (x, yb + hh / 2, z), PINE2, 12, r2=.02))
        out.append(cyly(r * .7, hh * .25, (x, yb + hh * .62, z), SNOW, 12, r2=.02))
    out.append(sph(.08, (x, y0 + .55 + h * .8 + .1, z), BRASS, (1, 1.2, .4)))
    for k in range(14):
        a = k * 2.4; t = k / 14; rr = .65 * (1 - t) + .1
        out.append(sph(.045, (x + math.cos(a) * rr, y0 + .7 + t * h * .7, z + math.sin(a) * rr), [BERRY, BRASS, GIFT3][k % 3]))
    return out
def luggage_cart(x, z):
    y0 = .45; out = [box(1.5, .08, .8, (x, y0 + .35, z), OAK, .01)]
    for s in (-1, 1):
        for t in (-1, 1): out.append(cylz(.14, .06, (x + s * .55, y0 + .14, z + t * .36), HOOP, 16))
    out.append(tube([(x - .75, y0 + .35, z - .35), (x - .95, y0 + 1.1, z - .35), (x - .95, y0 + 1.1, z + .35), (x - .75, y0 + .35, z + .35)], .02, IRON))
    out += [box(.7, .45, .4, (x - .25, y0 + .62, z - .15), LEATH, .03), box(.55, .35, .35, (x + .4, y0 + .57, z + .1), LEATH2, .03), box(.45, .28, .3, (x - .2, y0 + 1.0, z - .1), LEATH, .03)]
    for bx_ in (-.25,): out.append(box(.04, .46, .42, (x + bx_ - .2, y0 + .62, z - .15), BRASS)); out.append(box(.04, .46, .42, (x + bx_ + .2, y0 + .62, z - .15), BRASS))
    out.append(tube([(x - .32, y0 + .87, z - .15), (x - .3, y0 + .95, z - .15), (x - .2, y0 + .95, z - .15), (x - .18, y0 + .87, z - .15)], .012, BLACK))
    for k, (dx, dz, w, m_) in enumerate(((.42, -.2, .28, GIFT2), (.45, .15, .22, GIFT1), (.5, -.15, .18, GIFT3))):
        yy = y0 + .39 + (.36 if k == 1 else 0) + w / 2
        out.append(box(w, w, w, (x + dx, yy + (0 if k != 1 else .0), z + dz), m_, .008)); out.append(box(w + .01, w + .01, .04, (x + dx, yy, z + dz), BRASS)); out.append(box(.04, w + .01, w + .01, (x + dx, yy, z + dz), BRASS))
    return out
def sled(x, z):
    y0 = .45; out = []
    for s in (-1, 1): out.append(tube([(x - .6, y0 + .03, z + s * .25), (x + .5, y0 + .03, z + s * .25), (x + .7, y0 + .12, z + s * .25), (x + .72, y0 + .28, z + s * .25), (x + .6, y0 + .32, z + s * .25)], .02, BRASS))
    for k in range(5): out.append(box(.12, .03, .6, (x - .45 + k * .22, y0 + .2, z), mat('sledred', 0xb3263a, .5), .01))
    for s in (-1, 1):
        for t in (-.35, .35): out.append(box(.03, .17, .03, (x + t, y0 + .11, z + s * .25), BRASS))
    out += [box(.3, .3, .3, (x - .2, y0 + .37, z), GIFT1, .01), box(.22, .22, .22, (x + .15, y0 + .33, z + .05), GIFT2, .01)]
    return out
props = []
for bx in (-1.5, 6.5): props += bench(bx, PZ0 - 1.15)
lamps = []
for lx in (-4, 4, 13.5):
    o_, l_ = victorian_lamp(lx, PZ1 + .5); props += o_; lamps += l_
props += potted_tree(HX + HW / 2 + .75, hz + .6, 1.6) + potted_tree(HX - HW / 2 - .55, hz + .6, 1.6)
props += luggage_cart(10.5, PZ0 - 1.25) + sled(15.5, PZ0 - 1.0)
# lush garland: clustered needles in two greens, red bows at each swag, baubles and warm bulbs
gar = []
for i in range(110):
    t = i / 109; x = CX0 + (CX1 - CX0) * t; y = .45 + 3.0 - .28 * abs(math.sin(t * math.pi * 6))
    gar.append(sph(.12, (x, y, PZ1 + .62 + random.uniform(-.03, .03)), PINE if i % 2 else PINE2, (1.25, .95, 1.0)))
    if i % 5 == 2: gar.append(sph(.045, (x, y - .1, PZ1 + .5), [BERRY, BRASS, GIFT3][i % 3]))
    if i % 4 == 0: lamps.append(sph(.035, (x, y + .06, PZ1 + .5), LAMP))
for k in range(7):
    x = CX0 + (CX1 - CX0) * k / 6; y = .45 + 3.0
    gar += [sph(.11, (x - .1, y, PZ1 + .5), BOW, (1.4, .8, .5)), sph(.11, (x + .1, y, PZ1 + .5), BOW, (1.4, .8, .5)), sph(.05, (x, y, PZ1 + .48), BOW)]
    gar += [box(.06, .28, .02, (x - .05, y - .2, PZ1 + .5), BOW, rot=(0, .3, 0)), box(.06, .28, .02, (x + .05, y - .2, PZ1 + .5), BOW, rot=(0, -.3, 0))]
gar += props
station = join('station', st + gar); lamps = join('station_lamps', lamps)

# ================= TRAIN (built facing +x, origin on the rail top at its centre) =================
RAIL = .37
def wheel(x, z, r, out):
    w = cylz(r, .12, (x, RAIL + r, z), BLACK, 20); out.append(w); out.append(cylz(r * .55, .14, (x, RAIL + r, z), RED, 12)); out.append(cylz(r * .18, .16, (x, RAIL + r, z), GOLD, 8))
loco = []
loco.append(box(5.6, .35, 1.9, (0, RAIL + .75, 0), BLACK))                     # frame
loco.append(cylx(.72, 3.3, (.75, RAIL + 1.65, 0), RED, 32))                       # boiler
for bx in (-.5, .6, 1.7): loco.append(cylx(.745, .08, (bx, RAIL + 1.65, 0), GOLD, 32))
loco.append(cylx(.76, .7, (2.55, RAIL + 1.65, 0), BLACK, 32))                     # smokebox
loco.append(cylx(.5, .06, (2.93, RAIL + 1.65, 0), mat('smokedoor', 0x2a2a30, .4, .4), 24))
loco.append(cyly(.2, .7, (2.45, RAIL + 2.6, 0), BLACK, 16)); loco.append(cyly(.32, .3, (2.45, RAIL + 3.05, 0), BLACK, 16, r2=.22))  # chimney
loco.append(sph(.32, (1.1, RAIL + 2.35, 0), GOLD, (1, .9, 1)))                    # dome
loco.append(sph(.2, (.2, RAIL + 2.3, 0), GOLD))
loco.append(box(1.9, 2.0, 2.2, (-1.85, RAIL + 2.05, 0), RED, .04))               # cab
loco.append(box(2.2, .14, 2.5, (-1.85, RAIL + 3.12, 0), BLACK, .05)); loco.append(box(2.1, .1, 2.3, (-1.85, RAIL + 3.24, 0), SNOW, .04))
for s in (-1, 1):
    loco.append(box(.9, .8, .04, (-1.85, RAIL + 2.45, s * 1.11), WIN))
    loco.append(box(1.9, .07, .05, (-1.85, RAIL + 1.6, s * 1.115), GOLD))
loco.append(box(.12, .5, 2.2, (2.95, RAIL + .85, 0), RED))                        # buffer beam
for s in (-1, 1): loco.append(cylx(.13, .3, (3.12, RAIL + .9, s * .7), GOLD, 12))
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.1, radius2=.1, depth=.8, location=G(3.15, RAIL + .35, 0), rotation=(0, math.pi / 2, math.pi / 4)); cc = bpy.context.object; fin(cc, BLACK); apply(cc); loco.append(cc)
loco.append(sph(.17, (2.95, RAIL + 2.2, 0), LAMP))                                 # headlamp
bpy.ops.mesh.primitive_torus_add(major_radius=.36, minor_radius=.09, location=G(2.99, RAIL + 1.65, 0), rotation=(0, math.pi / 2, 0)); wr = bpy.context.object; fin(wr, PINE, True); apply(wr); loco.append(wr)
loco.append(sph(.09, (3.03, RAIL + 1.3, 0), BERRY))
for x in (-1.2, .2, 1.6): wheel(x, .78, .55, loco); wheel(x, -.78, .55, loco)
wheel(2.55, .78, .3, loco); wheel(2.55, -.78, .3, loco)
for s in (-1, 1): loco.append(box(3.0, .08, .06, (.2, RAIL + .55, s * .86), STEEL))  # coupling rods
loco = join('loco', loco)
tender = [box(3.0, 1.5, 2.1, (0, RAIL + 1.35, 0), RED, .04), box(3.1, .1, 2.2, (0, RAIL + 2.1, 0), GOLD), box(2.6, .3, 1.8, (0, RAIL + 2.15, 0), COAL), box(3.0, .3, 1.8, (0, RAIL + .55, 0), BLACK)]
for x in (-.8, .8): wheel(x, .78, .38, tender); wheel(x, -.78, .38, tender)
tender = join('tender', tender)
car = [box(7.0, 2.1, 2.4, (0, RAIL + 1.75, 0), RED, .05), box(7.05, .5, 2.42, (0, RAIL + 2.15, 0), CREAM), box(7.0, .3, 2.0, (0, RAIL + .6, 0), BLACK)]
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.35, depth=7.2, location=G(0, RAIL + 2.35, 0), rotation=(0, math.pi / 2, 0)); rf = bpy.context.object; rf.scale = (1, .38, 1)  # scale y(blender)=game z? keep round-ish
bm = bmesh.new(); bm.from_mesh(rf.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -.05], context='VERTS'); bm.to_mesh(rf.data); bm.free()
rf.scale = (1, .92, .45); fin(rf, BLACK, True); apply(rf); car.append(rf)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.3, depth=6.8, location=G(0, RAIL + 2.42, 0), rotation=(0, math.pi / 2, 0)); sr = bpy.context.object
bm = bmesh.new(); bm.from_mesh(sr.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < .35], context='VERTS'); bm.to_mesh(sr.data); bm.free()
sr.scale = (1, .9, .45); fin(sr, SNOW, True); apply(sr); car.append(sr)
for s in (-1, 1):
    for wx in (-2.4, -.8, .8, 2.4): car.append(box(1.1, .8, .04, (wx, RAIL + 2.15, s * 1.215), WIN))
    car.append(box(7.0, .06, .05, (0, RAIL + 1.68, s * 1.22), GOLD)); car.append(box(7.0, .06, .05, (0, RAIL + 2.62, s * 1.22), GOLD))
    bpy.ops.mesh.primitive_torus_add(major_radius=.28, minor_radius=.07, location=G(0, RAIL + 1.25, s * 1.25), rotation=(math.pi / 2, 0, 0)); w = bpy.context.object; fin(w, PINE, True); apply(w); car.append(w)
    car.append(sph(.07, (0, RAIL + 1.0, s * 1.28), BERRY))
for x in (-2.6, -1.8, 1.8, 2.6): wheel(x, .78, .34, car); wheel(x, -.78, .34, car)
car = join('car', car)
for o, x in ((loco, 0), (tender, -6), (car, -12)):
    o.location.x += x  # only to separate them in the file; the game resets positions
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('STATION ok')
