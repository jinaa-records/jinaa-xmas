import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(3)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
MATS = {}
def mat(name, col, rough=.7, metal=0., alpha=1., emit=None):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    m.use_backface_culling = False
    MATS[name] = m; return m
SKIN = mat('skin', 0xf7d3c0, .5); SKIN2 = mat('skin_shade', 0xf0c8b8, .55)
COAT = mat('coat', 0xf7bfd0, .85); COATD = mat('coat_trim', 0xeda7bc, .85)
MINT = mat('mint', 0xa3e2cf, .95); TIGHT = mat('tights', 0xf3e9e4, .65); BOOT = mat('boot', 0xfbf8f3, .5)
HAIR = mat('hair', 0x35211c, .42); HAIR2 = mat('hair_hi', 0x4a2e25, .38)
SCLERA = mat('sclera', 0xfbf7f4, .3); IRIS = mat('iris', 0x4a2a1c, .25); PUPIL = mat('pupil', 0x120b09, .2); SHINE = mat('shine', 0xffffff, .05)
LASH = mat('lash', 0x1e1210, .5); BROW = mat('brow', 0x4a3028, .7)
LIPU = mat('lip_up', 0xdc7486, .35); LIPL = mat('lip_low', 0xe8899a, .3)
BLUSH = mat('blush', 0xffb3bf, .8, alpha=.3)
STAR = mat('star', 0xffd84d, .3, .3); BAG = mat('bag', 0xefe0c2, .6); GOLD = mat('gold', 0xe0b050, .3, .6); BTN = mat('button', 0xfdf6f0, .25)

P = []
def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    return o
def obj_from_bm(name, bm, m, smooth=True):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); return fin(o, m, smooth)
def sphere(name, r, loc, sc=(1, 1, 1), m=None, seg=24, ring=12, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = sc; fin(o, m); apply(o); return o
def cyl_between(name, a, b, r1, r2, m, seg=20):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    fin(o, m); apply(o); return o
def lathe(name, prof, m, seg=40, sy=1., cx=0., cap=True):
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((cx + math.cos(i / seg * 6.2832) * r, math.sin(i / seg * 6.2832) * r * sy, z)) for i in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    if cap: bm.faces.new(rings[-1][::-1])
    o = obj_from_bm(name, bm, m); sel(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); return o
def tube(name, pts, r, m, res=8):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    o = bpy.data.objects.new(name, cu); scn.collection.objects.link(o); o.data.materials.append(m)
    sel(o); bpy.ops.object.convert(target='MESH'); return bpy.context.object

# ================= HEAD =================
HC = Vector((0, 0, 1.52)); HA, HB, HCz = .077, .088, .107   # half width, half depth, half height
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=64, radius=1)
head = bpy.context.object; head.name = 'head'
bm = bmesh.new(); bm.from_mesh(head.data)
def g2(x, z, cx, cz, sx, sz): return math.exp(-(((x - cx) / sx) ** 2 + ((z - cz) / sz) ** 2))
for v in bm.verts:
    x, y, z = v.co
    if z < 0:  # V-line jaw
        t = -z; k = 1 - .36 * t ** 1.8; x *= k; y *= 1 - .12 * t * t
        if y < 0: y -= .03 * max(0, t - .75) * 3 * max(0, 1 - abs(x) * 4)  # soft chin point
    if y < 0:
        y *= .93  # flatter face
        y += .055 * (g2(x, z, .37, .06, .2, .12) + g2(x, z, -.37, .06, .2, .12))        # eye sockets
        y -= .04 * g2(x, z, 0, -.16, .08, .15)                                          # nose bridge
        y -= .05 * g2(x, z, 0, -.3, .11, .08)                                            # nose tip
        y -= .022 * g2(x, z, 0, -.55, .24, .09)                                          # lips area
        x *= 1 + .03 * g2(x, z, .45, -.25, .3, .2) + .03 * g2(x, z, -.45, -.25, .3, .2)  # cheeks
    v.co = Vector((x * HA, y * HB, z * HCz)) + HC
bm.to_mesh(head.data); bm.free(); fin(head, SKIN); head.modifiers.new('s', 'SUBSURF').levels = 1; apply(head)
P.append((head, 'head'))
deps = bpy.context.evaluated_depsgraph_get()
def surf(x, z, out=0.):   # point on the face surface seen from the front
    hit, loc, nor, idx = head.ray_cast(Vector((x, -.5, z)), Vector((0, 1, 0)))
    return (loc + nor * out) if hit else Vector((x, -.08, z))

# ears
for s in (1, -1):
    P.append((sphere('ear', .018, (HA * .98 * s, .006, 1.512), (.45, .8, 1.25), SKIN), 'head'))

# eyes
EZ = 1.523
for s in (1, -1):
    ex = .0265 * s; sp = surf(ex, EZ)
    c = sp + Vector((0, .0098, 0))
    P.append((sphere('sclera', .0136, c, (1, .95, .95), SCLERA, 20, 12), 'head'))
    P.append((sphere('iris', .009, c + Vector((0, -.0114, -.0003)), (1, .32, 1.08), IRIS, 20, 12), 'head'))
    P.append((sphere('pupil', .0043, c + Vector((0, -.0129, -.0003)), (1, .3, 1), PUPIL, 12, 8), 'head'))
    P.append((sphere('shine', .0021, c + Vector((.0032 * s * -1, -.0135, .003)), (1, .4, 1), SHINE, 8, 6), 'head'))
    # upper / lower lids (skin shells) shape an almond eye
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=.0146, location=c)
    lid = bpy.context.object; bm = bmesh.new(); bm.from_mesh(lid.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z - c.z) < .0088 - (v.co.x - c.x) * .1 * s], context='VERTS')
    bm.to_mesh(lid.data); bm.free(); fin(lid, SKIN); apply(lid); P.append((lid, 'head'))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=.0142, location=c)
    lo = bpy.context.object; bm = bmesh.new(); bm.from_mesh(lo.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (v.co.z - c.z) > -.0099], context='VERTS')
    bm.to_mesh(lo.data); bm.free(); fin(lo, SKIN); apply(lo); P.append((lo, 'head'))
    # lash line with an outer flick, and a soft crease
    pts = []
    for i in range(11):
        t = i / 10; a = math.pi * (.08 + .84 * t)
        px = c.x - math.cos(a) * .015 * s; pz = c.z + .0079 + math.sin(a) * .0024 + (.0014 * max(0, t - .75) * 4)
        py = c.y - math.sin(a) * .0098 - .002
        pts.append((px, py, pz))
    pts.append((c.x + .018 * s, c.y - .0035, c.z + .011))
    P.append((tube('lash', pts, .0011, LASH), 'head'))
    crease = [(c.x - math.cos(math.pi * (.15 + .7 * i / 8)) * .0138 * s, c.y - math.sin(math.pi * (.15 + .7 * i / 8)) * .0094 - .0012, c.z + .0123 + math.sin(math.pi * i / 8) * .0012) for i in range(9)]
    P.append((tube('crease', crease, .0004, SKIN2), 'head'))
    # brows: soft straight-arched
    bp = []
    for i in range(9):
        t = i / 8; bx = (.011 + .036 * t) * s; bz = EZ + .023 + math.sin(t * math.pi * .85) * .004 - t * .002
        bp.append(tuple(surf(bx, bz, .0009)))
    P.append((tube('brow', bp, .0013, BROW), 'head'))
    # blush
    P.append((sphere('blush', .012, surf(.042 * s, 1.497, -.0035), (1.4, .45, .75), BLUSH, 16, 8), 'head'))

# lips: soft natural shape
LZ = 1.462
lu = surf(0, LZ + .0034)
P.append((sphere('lipU', .0094, lu + Vector((0, .0036, 0)), (1.5, .45, .42), LIPU, 20, 10), 'head'))
ll = surf(0, LZ - .0038)
P.append((sphere('lipL', .0102, ll + Vector((0, .0041, 0)), (1.35, .5, .5), LIPL, 20, 10), 'head'))
P.append((sphere('lipshine', .0022, ll + Vector((.0028, -.0009, .0012)), (1.6, .4, .5), SHINE, 8, 6), 'head'))
# ================= HAIR (bob + bangs, strand ribbons) =================
def ell(phi, el, off):  # point on an offset head ellipsoid; phi=0 is the front (-Y)
    return Vector((math.sin(phi) * math.cos(el) * (HA + off), -math.cos(phi) * math.cos(el) * (HB + off), math.sin(el) * (HCz + off))) + HC
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=40, radius=1)
cap = bpy.context.object; bm = bmesh.new(); bm.from_mesh(cap.data); dl = []
for v in bm.verts:
    x, y, z = v.co; phi = math.atan2(x, -y); el = math.asin(max(-1, min(1, z)))
    front = abs(phi) < math.radians(62)
    if el < math.radians(-50) or (front and el < math.radians(18)): dl.append(v); continue
    off = .009 + (.006 if el < 0 else 0)
    p = ell(phi, el, off)
    if el < -.2:  # bob: swing out then tuck under at the ends
        t = (-.2 - el) / .7; sw = .012 * math.sin(min(t, 1) * math.pi * .8)
        d = Vector((p.x - HC.x, p.y - HC.y, 0)); d.normalize(); p += d * sw
    v.co = p
bmesh.ops.delete(bm, geom=dl, context='VERTS'); bm.to_mesh(cap.data); bm.free()
fin(cap, HAIR); cap.name = 'haircap'; cap.modifiers.new('so', 'SOLIDIFY').thickness = .006; apply(cap); P.append((cap, 'head'))

def ribbon(name, path, w0, w1, m):
    bm = bmesh.new(); L = []; R = []
    for i, p in enumerate(path):
        t = i / (len(path) - 1)
        tng = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        nrm = (p - HC).normalized(); side = tng.cross(nrm).normalized(); w = w0 + (w1 - w0) * t
        L.append(bm.verts.new(p - side * w / 2)); R.append(bm.verts.new(p + side * w / 2))
    for i in range(len(path) - 1): bm.faces.new((L[i], R[i], R[i + 1], L[i + 1]))
    o = obj_from_bm(name, bm, m); s = o.modifiers.new('so', 'SOLIDIFY'); s.thickness = .0025; apply(o); return o
strands = []
# side + back strands from the crown down to the bob ends
for i in range(64):
    phi = math.radians(64 + i * (232 / 63)) + random.uniform(-.03, .03)
    off = .014 + random.uniform(0, .006); endel = math.radians(-50 + random.uniform(-3, 3))
    path = []
    for k in range(22):
        t = k / 21; el = math.radians(84) + (endel - math.radians(84)) * t
        p = ell(phi * (.3 + .7 * min(1, t * 4)), el, off)
        if el < -.2:
            tt = (-.2 - el) / .7; d = Vector((p.x - HC.x, p.y - HC.y, 0)).normalized(); p += d * .013 * math.sin(min(tt, 1) * math.pi * .8)
        if t > .9: p += Vector((-(p.x - HC.x), -(p.y - HC.y), 0)) * (t - .9) * 1.2 + Vector((0, 0, .004))
        path.append(p)
    strands.append(ribbon('strand', path, .026, .012, HAIR2 if i % 3 == 0 else HAIR))
# face-framing side locks
for s in (1, -1):
    for j in range(3):
        phi = math.radians(58 + j * 4) * s; path = []
        for k in range(18):
            t = k / 17; el = math.radians(60) + (math.radians(-46) - math.radians(60)) * t
            p = ell(phi, el, .016 + j * .002)
            if t > .55: p += Vector((0, -.006 * (t - .55), 0)) + Vector((-s * .004 * (t - .55), 0, 0))
            path.append(p)
        strands.append(ribbon('lock', path, .02, .009, HAIR))
# soft full bangs
for i in range(28):
    phi = math.radians(-58 + i * (116 / 27)) + random.uniform(-.015, .015)
    endel = math.radians(15 + random.uniform(-2, 3) + abs(i - 13.5) * .55); path = []
    off = .011 + random.uniform(0, .005)
    for k in range(16):
        t = k / 15; el = math.radians(82) + (endel - math.radians(82)) * t
        path.append(ell(phi * min(1, .35 + t), el, off + .007 * math.sin(t * math.pi)))
    strands.append(ribbon('bang', path, .03, .011, HAIR2 if i % 4 == 1 else HAIR))
for st in strands: P.append((st, 'head'))

# star hair clip on her right side
bm = bmesh.new(); vs = []
for i in range(10):
    r = .019 if i % 2 == 0 else .008; a = math.pi / 2 + i * math.pi / 5
    vs.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
f = bm.faces.new(vs); ex = bmesh.ops.extrude_face_region(bm, geom=[f])
for v in [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y -= .005
star = obj_from_bm('starclip', bm, STAR, False)
sp = ell(math.radians(-68), math.radians(38), .02); star.location = sp; star.rotation_euler = (0, 0, math.radians(-68)); apply(star); P.append((star, 'head'))

# ================= NECK & BODY =================
P.append((cyl_between('neck', (0, .006, 1.3), (0, .008, 1.43), .033, .03, SKIN), 'head'))
# long tailored coat with a cinched waist
coat = lathe('coat', [(.255, .52), (.25, .54), (.225, .66), (.19, .82), (.15, .98), (.138, 1.04), (.148, 1.12), (.162, 1.22), (.16, 1.29), (.13, 1.335), (.06, 1.355)], COAT, sy=.72)
coat.modifiers.new('so', 'SOLIDIFY').thickness = .008; apply(coat); P.append((coat, 'spine'))
P.append((lathe('hem', [(.257, .52), (.257, .54)], COATD, sy=.72, cap=False), 'spine'))
belt = lathe('belt', [(.142, 1.0), (.142, 1.04)], COATD, sy=.74, cap=False); belt.modifiers.new('so', 'SOLIDIFY').thickness = .01; apply(belt); P.append((belt, 'spine'))
P.append((sphere('buckle', .016, (0, -.142 * .74 - .006, 1.02), (1.3, .35, 1), GOLD, 12, 8), 'spine'))
# lapels
for s in (1, -1):
    bm = bmesh.new(); pts = [(.012 * s, 1.335), (.075 * s, 1.31), (.06 * s, 1.24), (.028 * s, 1.14), (.008 * s, 1.15)]
    vs = []
    for x, z in pts:
        r = max(.13, .16 - (1.3 - z) * .1); y = -math.sqrt(max(0, 1 - (x / .16) ** 2)) * .16 * .72 - .006
        vs.append(bm.verts.new((x, y, z)))
    bm.faces.new(vs if s > 0 else vs[::-1]); lp = obj_from_bm('lapel', bm, COATD, False); lp.modifiers.new('so', 'SOLIDIFY').thickness = .006; apply(lp); P.append((lp, 'spine'))
for s in (1, -1):
    for z in (.92, .8, .68):
        rr = {.92: .165, .8: .19, .68: .215}[z]
        P.append((sphere('btn', .009, (.045 * s, -rr * .72 - .006, z), (1, .45, 1), BTN, 12, 6), 'spine'))
    P.append((sphere('pocket', .042, (.12 * s, -.15, .74), (1, .12, .35), COATD, 16, 6), 'spine'))
# mint skirt hem below the coat
sk = lathe('skirt', [(.245, .46), (.232, .53)], MINT, cap=False, sy=.74); sk.modifiers.new('so', 'SOLIDIFY').thickness = .006; apply(sk); P.append((sk, 'hips'))

# chunky knit scarf
bpy.ops.mesh.primitive_torus_add(major_radius=.068, minor_radius=.032, location=(0, .004, 1.375), major_segments=48, minor_segments=14)
sc = bpy.context.object; bm = bmesh.new(); bm.from_mesh(sc.data)
for v in bm.verts:
    a = math.atan2(v.co.y - .004, v.co.x); v.co.z += .004 * math.sin(a * 16); v.co.x *= 1.12
bm.to_mesh(sc.data); bm.free(); fin(sc, MINT); P.append((sc, 'spine'))
bpy.ops.mesh.primitive_cube_add(size=1, location=(.04, -.122, 1.24)); tl = bpy.context.object
tl.scale = (.055, .02, .2); tl.rotation_euler = (math.radians(-10), 0, math.radians(5)); m_ = tl.modifiers.new('b', 'BEVEL'); m_.width = .008; m_.segments = 3; fin(tl, MINT); apply(tl); P.append((tl, 'spine'))
for i in range(6): P.append((cyl_between('fringe', (.018 + i * .009, -.132, 1.142), (.018 + i * .009, -.134, 1.115), .0025, .002, MINT, 6), 'spine'))

# crossbody bag
bpy.ops.mesh.primitive_cube_add(size=1, location=(-.2, -.03, .9)); bg = bpy.context.object; bg.scale = (.045, .12, .09)
m_ = bg.modifiers.new('b', 'BEVEL'); m_.width = .015; m_.segments = 4; fin(bg, BAG); apply(bg); P.append((bg, 'spine'))
P.append((sphere('clasp', .008, (-.2, -.091, .92), (1, .4, 1), GOLD, 10, 6), 'spine'))
P.append((cyl_between('strap', (.11, -.118, 1.31), (-.19, -.13, .94), .005, .005, BAG, 8), 'spine'))

# arms (slim sleeves) + hands
for s, side in ((1, 'L'), (-1, 'R')):
    sh, el, wr = (.162 * s, 0, 1.31), (.188 * s, .008, 1.06), (.198 * s, -.006, .84)
    P.append((sphere('shoulder.' + side, .042, sh, m=COAT, seg=20, ring=10), 'upperarm.' + side))
    P.append((cyl_between('upper.' + side, sh, el, .04, .035, COAT), 'upperarm.' + side))
    P.append((sphere('elbow.' + side, .035, el, m=COAT, seg=16, ring=8), 'forearm.' + side))
    P.append((cyl_between('fore.' + side, el, wr, .035, .037, COAT), 'forearm.' + side))
    P.append((cyl_between('cuff.' + side, (wr[0], wr[1], wr[2] + .025), (wr[0], wr[1], wr[2] - .005), .039, .039, COATD), 'forearm.' + side))
    hc = Vector((wr[0] - .002 * s, wr[1] - .006, wr[2] - .06))
    P.append((sphere('palm.' + side, .032, hc, (.55, .95, 1.25), SKIN, 16, 10), 'forearm.' + side))
    P.append((sphere('fingers.' + side, .022, hc + Vector((0, -.004, -.045)), (.5, .9, 1.3), SKIN, 14, 8), 'forearm.' + side))
    P.append((cyl_between('thumb.' + side, hc + Vector((-.012 * s, -.02, .01)), hc + Vector((-.016 * s, -.034, -.02)), .0085, .007, SKIN, 10), 'forearm.' + side))

# legs (long and slim) + white ankle boots with a small heel
for s, side in ((1, 'L'), (-1, 'R')):
    x = .07 * s
    P.append((lathe('thigh.' + side, [(.058, .8), (.052, .62), (.043, .45)], TIGHT, cx=x, sy=.92, cap=False), 'thigh.' + side))
    P.append((lathe('shin.' + side, [(.043, .45), (.041, .4), (.046, .31), (.04, .22), (.03, .13), (.029, .1)], TIGHT, cx=x, sy=.9, cap=False), 'shin.' + side))
    P.append((sphere('knee.' + side, .041, (x, -.003, .43), (1, .95, 1), TIGHT, 16, 8), 'shin.' + side))
    P.append((lathe('bootshaft.' + side, [(.035, .045), (.036, .1), (.039, .19), (.04, .2)], BOOT, cx=x, sy=.95, cap=False), 'shin.' + side))
    ft = sphere('foot.' + side, .042, (x, -.04, .035), (.85, 2.0, .75), BOOT, 20, 12); P.append((ft, 'shin.' + side))
    P.append((cyl_between('heel.' + side, (x, .03, .0), (x, .03, .04), .02, .024, BOOT, 12), 'shin.' + side))
    P.append((cyl_between('sole.' + side, (x, -.05, .0), (x, -.05, .008), .04, .04, mat('sole', 0xe6d8cc, .9), 16), 'shin.' + side))

# ================= RIG + ANIMATION =================
ad = bpy.data.armatures.new('JinaRig'); rig = bpy.data.objects.new('Jina', ad); scn.collection.objects.link(rig)
sel(rig); bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
def bone(n, h, t, par=None):
    b = eb.new(n); b.head = h; b.tail = t; b.roll = 0
    if par: b.parent = eb[par]
bone('root', (0, 0, 0), (0, 0, .1)); bone('hips', (0, 0, .78), (0, 0, .95), 'root'); bone('spine', (0, 0, .95), (0, 0, 1.33), 'hips'); bone('head', (0, 0, 1.38), (0, 0, 1.64), 'spine')
for s, side in ((1, 'L'), (-1, 'R')):
    bone('thigh.' + side, (.07 * s, 0, .8), (.07 * s, 0, .44), 'hips'); bone('shin.' + side, (.07 * s, 0, .44), (.07 * s, 0, .07), 'thigh.' + side)
    bone('upperarm.' + side, (.162 * s, 0, 1.31), (.188 * s, .008, 1.06), 'spine'); bone('forearm.' + side, (.188 * s, .008, 1.06), (.198 * s, -.006, .84), 'upperarm.' + side)
bpy.ops.object.mode_set(mode='OBJECT')
for o, b in P:
    mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = b; bpy.context.view_layer.update(); o.matrix_world = mw

rig.animation_data_create()
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
def act(name, keys, loc=None):
    a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data.action = a
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for bn, seq in keys.items():
        for f, r in seq:
            rig.pose.bones[bn].rotation_euler = r; rig.pose.bones[bn].keyframe_insert('rotation_euler', frame=f)
    for f, l in (loc or []):
        rig.pose.bones['root'].location = l; rig.pose.bones['root'].keyframe_insert('location', frame=f)
def X(a): return (a, 0, 0)
act('Walk', {
 'thigh.L': [(0, X(-.42)), (6, X(0)), (12, X(.36)), (18, X(0)), (24, X(-.42))], 'thigh.R': [(0, X(.36)), (6, X(0)), (12, X(-.42)), (18, X(0)), (24, X(.36))],
 'shin.L': [(0, X(.06)), (6, X(.1)), (12, X(.3)), (18, X(.7)), (24, X(.06))], 'shin.R': [(0, X(.3)), (6, X(.7)), (12, X(.06)), (18, X(.1)), (24, X(.3))],
 'upperarm.L': [(0, (.32, 0, -.06)), (12, (-.3, 0, -.06)), (24, (.32, 0, -.06))], 'upperarm.R': [(0, (-.3, 0, .06)), (12, (.32, 0, .06)), (24, (-.3, 0, .06))],
 'forearm.L': [(0, X(-.12)), (12, X(-.4)), (24, X(-.12))], 'forearm.R': [(0, X(-.4)), (12, X(-.12)), (24, X(-.4))],
 'hips': [(0, (0, 0, -.06)), (12, (0, 0, .06)), (24, (0, 0, -.06))], 'spine': [(0, (0, 0, .09)), (12, (0, 0, -.09)), (24, (0, 0, .09))],
 'head': [(0, (0, 0, -.04)), (12, (0, 0, .04)), (24, (0, 0, -.04))]},
 loc=[(0, (0, 0, 0)), (6, (0, 0, .02)), (12, (0, 0, 0)), (18, (0, 0, .02)), (24, (0, 0, 0))])
act('Idle', {'spine': [(0, X(0)), (36, X(-.02)), (72, X(0))], 'head': [(0, (0, 0, 0)), (24, (.03, .04, .06)), (54, (-.01, -.02, -.05)), (72, (0, 0, 0))],
 'upperarm.L': [(0, (0, 0, -.07)), (36, (0, 0, -.1)), (72, (0, 0, -.07))], 'upperarm.R': [(0, (0, 0, .07)), (36, (0, 0, .1)), (72, (0, 0, .07))],
 'forearm.L': [(0, X(-.12)), (72, X(-.12))], 'forearm.R': [(0, X(-.12)), (72, X(-.12))], 'thigh.L': [(0, (0, 0, .03)), (72, (0, 0, .03))], 'shin.L': [(0, X(.08)), (72, X(.08))]})
act('PoseOpen', {'upperarm.L': [(0, (0, 0, -1.15))], 'upperarm.R': [(0, (0, 0, 1.15))], 'forearm.L': [(0, (0, 0, -.25))], 'forearm.R': [(0, (0, 0, .25))], 'head': [(0, (0, 0, .14))], 'thigh.L': [(0, (0, 0, .06))]})
act('PoseWave', {'upperarm.R': [(0, (0, 0, 2.5))], 'forearm.R': [(0, (0, 0, .4))], 'upperarm.L': [(0, (0, 0, -.08))], 'forearm.L': [(0, X(-.3))], 'head': [(0, (0, .14, 0))]})
act('PoseV', {'upperarm.R': [(0, (-1.5, 0, .75))], 'forearm.R': [(0, (-1.45, 0, 0))], 'upperarm.L': [(0, X(-.25))], 'forearm.L': [(0, X(-1.25))], 'head': [(0, (0, -.16, 0))]})
rig.animation_data.action = None
for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
for a in bpy.data.actions:
    tr = rig.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, 0, a); tr.mute = True
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_apply=True)
print('DONE', len(P))
