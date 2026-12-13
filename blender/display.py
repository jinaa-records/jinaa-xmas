import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
# local frame: x = along the shop window (0..W), o = out of the wall (blender -y), z = up from the ground
W, Z0, Z1, D = 5.6, .55, 3.0, .78

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
MATS = {}
def mat(name, col, rough=.6, metal=0., emit=None, es=2., alpha=1., vcol=False):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = es
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    MATS[name] = m; return m
def P(x, o, z): return Vector((x, -o, z))
def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=False):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def box(x0, x1, o0, o1, z0, z1, m, bev=0.):
    bpy.ops.mesh.primitive_cube_add(size=1, location=P((x0 + x1) / 2, (o0 + o1) / 2, (z0 + z1) / 2)); b = bpy.context.object
    b.scale = (abs(x1 - x0), abs(o1 - o0), abs(z1 - z0))
    if bev:
        md = b.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 2
    fin(b, m); apply(b); return b
def cyl(x, o, z, r, h, m, v=20, r2=None, smooth=True):
    v = min(32, max(8, int(v * 1.5)))
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=P(x, o, z + h / 2))
    else: bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=h, location=P(x, o, z + h / 2))
    c = bpy.context.object
    if r2 is None and h > .02 and r > .02:
        md = c.modifiers.new('b', 'BEVEL'); md.width = min(.01, r * .15, h * .2); md.segments = 2; md.limit_method = 'ANGLE'
    fin(c, m, smooth); apply(c)
    return c
def sph(x, o, z, r, m, sc=(1, 1, 1), seg=14):
    seg = min(24, max(10, int(seg * 1.6)))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=max(6, seg // 2), radius=r, location=P(x, o, z)); s = bpy.context.object
    s.scale = sc; fin(s, m, True); apply(s); return s
def tor(x, o, z, R, r, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=24, minor_segments=8, location=P(x, o, z), rotation=rot)
    t = bpy.context.object; fin(t, m, True); apply(t); return t

STRIPE = mat('stripe', 0xffffff, .3, vcol=True)
def tube(pts, r, cols, pitch=.06, ring=14, name='tube', caps=True, width=.5):
    """tube along pts (Vectors); vertex colours as helical stripes (cols[0] base, cols[1] stripe)"""
    bm = bmesh.new(); cl = bm.loops.layers.color.new('Col'); rings = []
    s_acc = 0; prev = None; nrm = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        if nrm is None:
            nrm = t.cross(Vector((0, 0, 1)) if abs(t.z) < .9 else Vector((1, 0, 0))).normalized()
        else:
            nrm = (nrm - t * nrm.dot(t)).normalized()
        bi = t.cross(nrm)
        if prev is not None: s_acc += (p - prev).length
        prev = p
        rr = r(i / (len(pts) - 1)) if callable(r) else r
        rings.append(([bm.verts.new(p + (nrm * math.cos(a) + bi * math.sin(a)) * rr) for a in [k / ring * 2 * math.pi for k in range(ring)]], s_acc))
    def colr(s, k):
        f = (s / pitch + k / ring) % 1.0
        c = cols[1] if f < width else cols[0]
        return (*lin(c), 1)
    for i in range(len(rings) - 1):
        (a, sa), (b, sb) = rings[i], rings[i + 1]
        for k in range(ring):
            f = bm.faces.new([a[k], a[(k + 1) % ring], b[(k + 1) % ring], b[k]])
            for lp, (s, kk) in zip(f.loops, [(sa, k), (sa, k + 1), (sb, k + 1), (sb, k)]): lp[cl] = colr(s, kk)
    if caps:
        for vs, s in (rings[0], rings[-1]):
            f = bm.faces.new(vs if s == rings[-1][1] else list(reversed(vs)))
            for lp in f.loops: lp[cl] = (*lin(cols[0]), 1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); scn.collection.objects.link(o)
    fin(o, STRIPE, True); return o

def cane(x, o, z, h, r, rot=0., tilt=0., cols=(0xffffff, 0xd8182c), hook=None):
    hook = hook or h * .16
    pts = [Vector((0, 0, z0)) for z0 in [h * i / 24 for i in range(25)]]
    for k in range(1, 15):
        a = k / 14 * math.pi; pts.append(Vector((hook - math.cos(a) * hook, 0, h + math.sin(a) * hook)))
    pts.append(Vector((2 * hook, 0, h - hook * .4)))
    M = Matrix.Translation(P(x, o, z)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y')
    return tube([M @ p for p in pts], r, cols, pitch=r * 7, name='cane')

def lolly(x, o, z, R, stick, cols, rot=0.):
    # flat spiral disc made of a tube spiral
    pts = []; n = 120
    for i in range(n + 1):
        t = i / n; a = t * 4.2 * 2 * math.pi; rr = .012 + t * (R - .012)
        pts.append(Vector((math.cos(a) * rr, 0, math.sin(a) * rr)))
    M = Matrix.Translation(P(x, o, z + stick)) @ Matrix.Rotation(rot, 4, 'Z')
    sp = tube([M @ p for p in pts], R * .13, cols, pitch=R * 1.4, ring=8, name='lolly', width=.5)
    st = cyl(x, o, z, .008, stick, mat('stick', 0xf4eee0, .7), v=8)
    return [sp, st]

def wrapped(x, o, z, r, col, rot=0.):
    m = mat('wrap%06x' % col, col, .25)
    s = sph(x, o, z, r, m, (1.3, 1, 1), 12)
    out = [s]
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=r * .75, radius2=.002, depth=r * .9, location=P(x + sd * r * 1.6, o, z), rotation=(0, sd * math.pi / 2, 0))
        c = bpy.context.object; fin(c, m); apply(c); out.append(c)
    for q in out: q.rotation_euler = (0, 0, 0)
    return out

def gift(x, o, z, w, d, h, col, rib, rot=0.):
    bm_ = mat('gift%06x' % col, col, .5); rm = mat('rib%06x' % rib, rib, .35, .2)
    parts = [box(x - w / 2, x + w / 2, o - d / 2, o + d / 2, z, z + h, bm_, .01),
             box(x - .018, x + .018, o - d / 2 - .004, o + d / 2 + .004, z - .002, z + h + .004, rm),
             box(x - w / 2 - .004, x + w / 2 + .004, o - .018, o + .018, z - .002, z + h + .004, rm)]
    for sd in (-1, 1):
        t = tor(x + sd * .045, o, z + h + .03, .04, .012, rm, (0, math.pi / 2 + sd * .5, 0)); parts.append(t)
    return parts

def jar(x, o, z, r, h, fill_cols, objs):
    g = mat('glass', 0xdff4ff, .05, alpha=.22)
    objs.append(cyl(x, o, z, r, h, g, 24))
    objs.append(cyl(x, o, z + h, r * .92, .05, mat('lidred', 0xd8182c, .4), 24))
    objs.append(cyl(x, o, z + h + .05, r * .5, .03, mat('lidred', 0xd8182c, .4), 16))
    rr = r * .22; n = 0
    for lay in range(int(h * .8 / (rr * 1.7))):
        for k in range(7):
            a = k / 7 * 6.283 + lay; d = r * .55 * (k % 2 + .4)
            c = fill_cols[(lay + k) % len(fill_cols)]
            objs.append(sph(x + math.cos(a) * d * .9, o + math.sin(a) * d * .9, z + .03 + rr + lay * rr * 1.7, rr, mat('gum%06x' % c, c, .2), seg=8)); n += 1

def bay(objs, trim, trim2, roofc):
    """protruding bay shop-window: plinth, frame, cornice, glass, fairy lights, floor"""
    T = mat('trim_' + trim, int(trim, 16), .5); T2 = mat('trim2_' + trim2, int(trim2, 16), .45); G = mat('gold', 0xe2b04e, .3, .7)
    objs += [box(-.12, W + .12, 0, D + .06, 0, Z0, T, .02), box(-.16, W + .16, 0, D + .12, Z0 - .06, Z0, T2, .015)]
    for xx in (.6, 2.0, 3.6, 5.0):
        objs.append(box(xx - .45, xx + .45, D + .061, D + .08, .12, Z0 - .14, T2, .01))       # plinth panels
    for xx in (-.06, W / 2, W + .06):
        objs.append(box(xx - .06, xx + .06, D - .06, D + .05, Z0, Z1, T, .01))                 # posts
    for xx in (-.06, W + .06):
        objs.append(box(xx - .06, xx + .06, 0, D, Z0, Z1, T))                                   # side posts against wall
        objs.append(box(xx - .07, xx + .07, D * .5 - .03, D * .5 + .03, Z0, Z1, T))
    objs.append(box(-.18, W + .18, 0, D + .16, Z1, Z1 + .16, T2, .02))                          # cornice
    objs.append(box(-.22, W + .22, 0, D + .2, Z1 + .16, Z1 + .3, T, .02))
    objs.append(box(-.2, W + .2, 0, D + .18, Z1 + .3, Z1 + .36, mat('snowd', 0xf4f7ff, .9), .03))
    objs.append(box(.1, W - .1, D - .03, D + .02, Z1 - .2, Z1 - .02, T2))                       # transom bar
    objs.append(box(0, W, .02, D - .02, Z1 - .04, Z1, mat('lightstrip', 0xfff3d6, .3, emit=0xffe2b0, es=3.)))
    # glass (front + sides)
    g = mat('glass', 0xdff4ff, .05, alpha=.22)
    objs.append(box(0, W, D - .012, D - .002, Z0, Z1 - .2, g)); objs.append(box(-.01, .0, 0, D, Z0, Z1, g)); objs.append(box(W, W + .01, 0, D, Z0, Z1, g))
    # gold lettering bar on the glass bottom
    objs.append(box(.25, W - .25, D, D + .006, Z0 + .04, Z0 + .07, G))
    # fairy lights scalloped along the top
    bl = []
    for i in range(46):
        t = i / 45; x = -.1 + (W + .2) * t; z = Z1 - .25 - .12 * abs(math.sin(t * math.pi * 6))
        c = [0xffd27a, 0xff6b8a, 0x8fe6cf, 0xffffff][i % 4]
        bl.append(sph(x, D + .05, z, .022, mat('fl%06x' % c, c, .2, emit=c, es=4.), seg=8))
    objs += bl
    # garland on the cornice
    for i in range(40):
        t = i / 39; x = -.15 + (W + .3) * t
        objs.append(sph(x, D + .2, Z1 + .06 - .1 * abs(math.sin(t * math.pi * 4)), .07, mat('pine', 0x23704a, .8), (1.3, 1, .9), 8))
        if i % 3 == 0: objs.append(sph(x, D + .26, Z1 + .02 - .1 * abs(math.sin(t * math.pi * 4)), .03, mat('berry', 0xd1263f, .3), seg=8))
    # small roof over the bay
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in (P(-.25, 0, Z1 + .36), P(W + .25, 0, Z1 + .36), P(W + .25, D + .3, Z1 + .36), P(-.25, D + .3, Z1 + .36))]
    bm.faces.new(vs); me = bpy.data.meshes.new('r'); bm.to_mesh(me); bm.free()

def group(name, objs):
    objs = [o for o in objs if o]
    by = {}
    for o in objs: by.setdefault(o.data.materials[0].name, []).append(o)
    root = bpy.data.objects.new(name, None); scn.collection.objects.link(root)
    for mn, lst in by.items():
        sel(lst[0])
        for q in lst[1:]: q.select_set(True)
        bpy.ops.object.join(); j = bpy.context.object; j.name = name + '_' + mn; j.parent = root
    return root

# ================= CANDY CANE SHOP =================
C = []
bay(C, 'e8475f', 'ffffff', 'e8475f')
VEL = mat('velvet', 0x9e1630, .9)
C.append(box(0, W, 0, D - .02, Z0, Z0 + .05, VEL))                                   # velvet floor
C.append(box(.05, W - .05, 0, .3, Z0 + .05, Z0 + .3, mat('stepw', 0xfff4f6, .5), .02))   # riser at the back
C.append(box(.1, W - .1, .0, .32, 1.85, 1.89, mat('shelfw', 0xffffff, .4), .01))       # back shelf
for xx in (.4, W - .4): C.append(box(xx - .02, xx + .02, .0, .3, 1.6, 1.85, mat('shelfw', 0xffffff, .4)))
# striped bucket with giant canes (left)
C.append(tube([P(.75, .42, Z0 + .05 + k * .04) for k in range(9)], .2, (0xffffff, 0xd8182c), pitch=.2, ring=24, name='bucket', width=.5))
for i, (rot, tl, h) in enumerate([(.3, .12, 1.25), (2.2, -.16, 1.1), (4.0, .08, 1.35), (1.2, .25, 1.0), (5.2, -.05, 1.18)]):
    C.append(cane(.75 + math.cos(rot) * .07, .42 + math.sin(rot) * .07, Z0 + .1, h, .03, rot, tl, (0xffffff, [0xd8182c, 0x2a9a5a, 0xd8182c, 0xe8558f, 0xd8182c][i])))
# tiered cake stand with candies (centre)
WH = mat('standw', 0xfffafc, .3); GD = mat('gold', 0xe2b04e, .3, .7)
for k, (r, zz) in enumerate([(.42, .0), (.31, .38), (.2, .72)]):
    C.append(cyl(2.8, .42, Z0 + .05 + zz, r, .035, WH, 32)); C.append(tor(2.8, .42, Z0 + .085 + zz, r, .012, GD))
    if k < 2: C.append(cyl(2.8, .42, Z0 + .085 + zz, .025, .3, GD, 12))
    for j in range(int(r * 26)):
        a = j / int(r * 26) * 6.283 + k; rr = r * .78
        col = [0xff6b8a, 0x8fe6cf, 0xffd166, 0xffffff, 0xc39bff, 0xff9f43][(j + k) % 6]
        C += wrapped(2.8 + math.cos(a) * rr, .42 + math.sin(a) * rr, Z0 + .12 + zz, .03, col)
C += lolly(2.8, .42, Z0 + .89, .11, .22, (0xffffff, 0xff3a6e))
# lollipop jar (right)
jar(4.3, .4, Z0 + .05, .17, .38, [0xd8182c, 0xffffff, 0x2a9a5a, 0xffd166], C)
for i, (dx, do, rot, cols) in enumerate([(-.06, -.03, .2, (0xffffff, 0xe8558f)), (.07, .02, -.3, (0xffd166, 0x2aa7e0)), (0, .07, .5, (0xffffff, 0x2a9a5a)), (.05, -.08, -.6, (0xffffff, 0xd8182c))]):
    C += lolly(4.3 + dx, .4 + do, Z0 + .3, .12 + .02 * (i % 2), .5 + .12 * i, cols, rot)
# big swirl lollipops leaning at the front corners
C += lolly(1.65, .62, Z0 + .05, .22, .45, (0xffffff, 0xd8182c), .2)
C += lolly(5.1, .6, Z0 + .05, .2, .4, (0xfff2a6, 0x8a4fff), -.25)
# gingerbread house front-right
GB = mat('ginger', 0xa8652e, .8); IC = mat('icing', 0xffffff, .5)
C.append(box(3.75, 4.15, .5, .78, Z0 + .05, Z0 + .3, GB, .01))
bm = bmesh.new(); vv = [bm.verts.new(v) for v in (P(3.71, .48, Z0 + .3), P(4.19, .48, Z0 + .3), P(4.19, .8, Z0 + .3), P(3.71, .8, Z0 + .3), P(3.71, .64, Z0 + .52), P(4.19, .64, Z0 + .52))]
for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)): bm.faces.new([vv[i] for i in f])
me = bpy.data.meshes.new('rf'); bm.to_mesh(me); bm.free(); ro = bpy.data.objects.new('rf', me); scn.collection.objects.link(ro); fin(ro, IC); C.append(ro)
C.append(box(3.9, 4.0, .779, .785, Z0 + .05, Z0 + .2, mat('door2', 0x5a2e14, .7)))
for xx in (3.81, 4.09): C.append(box(xx - .03, xx + .03, .779, .786, Z0 + .17, Z0 + .23, mat('gwin', 0xffe08a, .3, emit=0xffc060, es=2.)))
for k in range(6): C.append(sph(3.73 + k * .09, .79, Z0 + .3, .016, mat('gum%06x' % [0xd8182c, 0x2a9a5a][k % 2], [0xd8182c, 0x2a9a5a][k % 2], .2), seg=8))
# jars on the back shelf
for i, (xx, cols) in enumerate([(1.0, [0xff6b8a, 0xffffff]), (1.9, [0x8fe6cf, 0xffd166]), (3.6, [0xc39bff, 0xff9f43]), (4.6, [0xd8182c, 0x2a9a5a])]):
    jar(xx, .17, 1.89, .12, .26, cols, C)
# little canes hanging from the transom
for i in range(9):
    x = .35 + i * .61; h = .32 + .06 * (i % 3)
    C.append(cane(x, .55, Z1 - .22 - h - .08, h, .014, math.pi + (i % 2) * .4, math.pi, (0xffffff, [0xd8182c, 0x2a9a5a][i % 2])))
    C.append(cyl(x, .55, Z1 - .24 - .02, .002, .2, mat('thread', 0xdddddd, .6), 4))
# wrapped candies scattered on the velvet
for i in range(16):
    col = [0xff6b8a, 0x8fe6cf, 0xffd166, 0xc39bff, 0xd8182c][i % 5]
    C += wrapped(random.uniform(1.25, 4.9), random.uniform(.55, .74), Z0 + .085, .028, col)
group('disp_candy', C)

# ================= MERRY WINDOW (gifts & toys) =================
Mx = []
bay(Mx, 'ff8fb3', 'ffffff', 'ff8fb3')
SNW = mat('cotton', 0xfbfcff, .95)
Mx.append(box(0, W, 0, D - .02, Z0, Z0 + .05, SNW))
for i in range(30): Mx.append(sph(random.uniform(.05, W - .05), random.uniform(.05, .72), Z0 + .05, random.uniform(.05, .12), SNW, (1, 1, .35), 10))
# mini christmas tree (left) with ornaments + star
PN = mat('treegreen', 0x1f6a46, .8)
Mx.append(cyl(.85, .38, Z0 + .05, .05, .15, mat('trunk', 0x6a4226, .8), 10))
for k in range(5):
    Mx.append(cyl(.85, .38, Z0 + .18 + k * .3, .48 - k * .08, .45, PN, 18, r2=.06))
for i in range(30):
    t = random.random(); zz = Z0 + .25 + t * 1.45; rr = (.46 - t * .38) * .95; a = random.uniform(0, 6.283)
    c = [0xd8182c, 0xe2b04e, 0xffffff, 0x2aa7e0][i % 4]
    Mx.append(sph(.85 + math.cos(a) * rr, .38 + math.sin(a) * rr, zz, .035, mat('orn%06x' % c, c, .2, .5 if c == 0xe2b04e else 0), seg=10))
for i in range(30):
    t = i / 29; zz = Z0 + .3 + t * 1.4; rr = (.45 - t * .37); a = t * 6.283 * 4
    Mx.append(sph(.85 + math.cos(a) * rr, .38 + math.sin(a) * rr, zz, .015, mat('fl%06x' % 0xffd27a, 0xffd27a, .2, emit=0xffd27a, es=4.), seg=6))
bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.09, radius2=.0, depth=.02, location=P(.85, .38, Z0 + 1.82), rotation=(math.pi / 2, 0, 0))
st = bpy.context.object; bm = bmesh.new(); bm.from_mesh(st.data)
for v in bm.verts:
    a = math.atan2(v.co.y, v.co.x); k = 1 if round((a + math.pi) / (2 * math.pi) * 10) % 2 == 0 else .45
    v.co.x *= k; v.co.y *= k
bm.to_mesh(st.data); bm.free(); fin(st, mat('starg', 0xffd84a, .3, .5, emit=0xffc020, es=2.5)); apply(st); Mx.append(st)
# gift stacks
for (x, o, z, w, d, h, c, r) in [(1.75, .4, Z0 + .05, .5, .45, .38, 0xd8182c, 0xe2b04e), (1.78, .42, Z0 + .43, .34, .32, .28, 0x2a9a5a, 0xffffff),
                                (1.8, .4, Z0 + .71, .2, .2, .2, 0xffffff, 0xd8182c), (2.35, .6, Z0 + .05, .3, .28, .22, 0x2aa7e0, 0xffffff),
                                (4.95, .45, Z0 + .05, .45, .4, .32, 0xc39bff, 0xffd166), (4.95, .45, Z0 + .37, .28, .26, .26, 0xffd166, 0xd8182c), (4.45, .66, Z0 + .05, .24, .22, .18, 0xff8fb3, 0xffffff)]:
    Mx += gift(x, o, z, w, d, h, c, r)
# teddy bear (centre) with red scarf
BR = mat('fur', 0xb07a4a, .95); BL = mat('furlight', 0xe2c2a0, .9); EYE = mat('eye', 0x1a1210, .2)
bx, bo, bz = 3.0, .42, Z0 + .05
Mx += [sph(bx, bo, bz + .3, .25, BR, (1, .9, 1.1)), sph(bx, bo + .12, bz + .28, .15, BL, (1, .6, 1.1)), sph(bx, bo, bz + .7, .19, BR),
       sph(bx, bo + .16, bz + .66, .075, BL, (1.2, 1, .9)), sph(bx, bo + .225, bz + .68, .025, EYE)]
for sd in (-1, 1):
    Mx += [sph(bx + sd * .14, bo + .02, bz + .86, .07, BR, (1, .6, 1)), sph(bx + sd * .14, bo + .04, bz + .86, .04, BL, (1, .5, 1)),
           sph(bx + sd * .07, bo + .16, bz + .75, .022, EYE), sph(bx + sd * .27, bo + .06, bz + .38, .09, BR, (1, 1, 1.7)),
           sph(bx + sd * .14, bo + .18, bz + .07, .1, BR, (1, 1.5, .8)), sph(bx + sd * .14, bo + .27, bz + .07, .06, BL, (1, .4, 1))]
Mx.append(tor(bx, bo, bz + .52, .14, .045, mat('scarf', 0xd8182c, .8), (0, 0, 0)))
Mx.append(box(bx + .06, bx + .14, bo + .14, bo + .2, bz + .3, bz + .5, mat('scarf', 0xd8182c, .8), .01))
# nutcracker soldier (right of bear)
nx, no, nz = 3.75, .38, Z0 + .05
RD = mat('ncred', 0xc8182c, .4); BK = mat('ncblack', 0x16161c, .4); GD = mat('gold', 0xe2b04e, .3, .7); SK = mat('skin', 0xf2d2b6, .6); WH2 = mat('ncwhite', 0xffffff, .5)
Mx += [cyl(nx, no, nz, .12, .06, BK, 16), cyl(nx - .045, no, nz + .06, .04, .38, BK if True else RD, 12), cyl(nx + .045, no, nz + .06, .04, .38, BK, 12),
       cyl(nx, no, nz + .44, .1, .4, RD, 16), cyl(nx, no, nz + .6, .102, .04, GD, 16), cyl(nx, no, nz + .84, .055, .05, GD, 12),
       sph(nx, no, nz + .98, .09, SK), sph(nx, no + .07, nz + .94, .05, WH2, (1.2, .6, 1)), cyl(nx, no, nz + 1.04, .095, .22, BK, 16), cyl(nx, no, nz + 1.26, .1, .02, GD, 16)]
for sd in (-1, 1): Mx.append(cyl(nx + sd * .13, no, nz + .5, .035, .32, RD, 10))
Mx.append(cyl(nx + .17, no + .02, nz + .45, .012, .6, GD, 8))
# toy train circling on an oval track at the front
TR = mat('rail', 0x7a7a84, .35, .6)
pts = [P(2.6 + math.cos(a) * .95, .62 + math.sin(a) * .1, Z0 + .07) for a in [k / 64 * 6.283 for k in range(65)]]
for sd in (-1, 1):
    Mx.append(tube([P(2.6 + math.cos(a) * (.95 + sd * .03), .62 + math.sin(a) * (.1 + sd * .03), Z0 + .065) for a in [k / 64 * 6.283 for k in range(65)]], .006, (0x8a8a94, 0x8a8a94), ring=5, name='rail'))
ER = mat('engred', 0xd8182c, .35); EB = mat('engblack', 0x18181e, .4)
tx = 2.05; to = .7
Mx += [box(tx, tx + .2, to - .05, to + .05, Z0 + .09, Z0 + .13, EB), cyl(tx + .12, to, Z0 + .13, .045, .1, ER, 14), box(tx, tx + .07, to - .055, to + .055, Z0 + .13, Z0 + .26, ER),
       box(tx - .01, tx + .08, to - .065, to + .065, Z0 + .26, Z0 + .28, EB), cyl(tx + .17, to, Z0 + .2, .015, .06, EB, 8)]
for xx in (tx + .04, tx + .16):
    for sd in (-1, 1): Mx.append(cyl(xx, to + sd * .055, Z0 + .07, .03, .01, GD, 12))
for k, c in enumerate([0x2a9a5a, 0x2aa7e0]):
    x0 = tx - .25 - k * .24
    Mx.append(box(x0, x0 + .2, to - .05, to + .05, Z0 + .09, Z0 + .2, mat('car%06x' % c, c, .4), .01))
    for xx in (x0 + .04, x0 + .16):
        for sd in (-1, 1): Mx.append(cyl(xx, to + sd * .055, Z0 + .07, .025, .01, GD, 10))
# hanging snowflakes & stars from the transom
for i in range(8):
    x = .5 + i * .66; z = Z1 - .55 - .15 * (i % 3)
    Mx.append(cyl(x, .5, z + .05, .002, Z1 - .26 - z - .05, mat('thread', 0xdddddd, .6), 4))
    if i % 2:
        for k in range(3):
            bpy.ops.mesh.primitive_cube_add(size=1); f = bpy.context.object; f.scale = (.18, .006, .016)
            f.rotation_euler = (0, k * math.pi / 3, 0); f.location = P(x, .5, z); fin(f, mat('flake', 0xeaf6ff, .3, emit=0xbfe6ff, es=.8)); apply(f); Mx.append(f)
    else:
        Mx.append(sph(x, .5, z, .05, mat('ornhang', 0xe2b04e, .25, .7), seg=12))
group('disp_merry', Mx)

bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('DISPLAY ok')
