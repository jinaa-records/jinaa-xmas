import bpy, bmesh, math, sys
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else '/home/claude/xmas/blender/out'
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)

MATS = {}
def mat(name, col, rough=.75, sheen=0.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value = rough
    MATS[name] = m; return m

def finish(o, m, smooth=True, sub=0):
    o.data.materials.clear(); o.data.materials.append(m)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    if sub:
        md = o.modifiers.new('s', 'SUBSURF'); md.levels = sub; md.render_levels = sub
    return o

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o

def apply_all(o):
    sel(o); bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for md in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)

def sphere(name, r, loc, scale=(1, 1, 1), m=None, seg=32, ring=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc)
    o = bpy.context.object; o.name = name; o.scale = scale; finish(o, m); apply_all(o); return o

def cyl_between(name, a, b, r1, r2, m, seg=20):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    finish(o, m); apply_all(o); return o

def lathe(name, prof, m, seg=40, sy=1.0, cap_top=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = [bm.verts.new((math.cos(i / seg * 6.2832) * r, math.sin(i / seg * 6.2832) * r * sy, z)) for i in range(seg)]
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    if cap_top: bm.faces.new(rings[-1][::-1])
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o)
    bpy.context.view_layer.update(); sel(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    finish(o, m); return o

# ---------- palette ----------
SKIN = mat('skin', 0xf7d9cb, .55)
COAT = mat('coat', 0xf6b9cb, .85)
COATD = mat('coat_trim', 0xee9fb6, .85)
MINT = mat('mint', 0x9fe0cc, .9)
TIGHT = mat('tights', 0xf5ede8, .7)
WHITE = mat('white', 0xfbf8f4, .9)
HAIR = mat('hair', 0x3a2420, .45)
EYE = mat('eye', 0x2a1a18, .2)
SHINE = mat('shine', 0xffffff, .1)
BLUSH = mat('blush', 0xffb6c2, .8)
LIP = mat('lip', 0xe06f86, .4)
STAR = mat('star', 0xffd84d, .35)
BAG = mat('bag', 0xefe0c2, .7)
BTN = mat('button', 0xffffff, .3)

P = []  # (object, bone)

# legs: hip z .62, knee .35, ankle .085 ; L = +X
for s, side in ((1, 'L'), (-1, 'R')):
    x = .068 * s
    P.append((cyl_between('thigh.' + side, (x, 0, .64), (x, 0, .34), .056, .046, TIGHT), 'thigh.' + side))
    P.append((cyl_between('shin.' + side, (x, 0, .35), (x, 0, .10), .046, .036, TIGHT), 'shin.' + side))
    P.append((sphere('knee.' + side, .046, (x, 0, .345), m=TIGHT, seg=16, ring=8), 'shin.' + side))
    boot = sphere('boot.' + side, .058, (x, -.022, .05), (0.95, 1.55, 0.95), WHITE)
    P.append((boot, 'shin.' + side))
    cuff = cyl_between('cuff.' + side, (x, 0, .07), (x, 0, .16), .05, .047, WHITE)
    P.append((cuff, 'shin.' + side))
    sole = cyl_between('sole.' + side, (x, -.02, .0), (x, -.02, .012), .055, .055, mat('sole', 0xe8d9cc, .9), 16)
    sole.scale = (1, 1.6, 1); apply_all(sole); P.append((sole, 'shin.' + side))

# skirt hem peeking under the coat
sk = lathe('skirt', [(.255, .555), (.232, .62), (.2, .69)], MINT, cap_top=False, sy=.82)
sk.modifiers.new('so', 'SOLIDIFY').thickness = .008; apply_all(sk); P.append((sk, 'hips'))

# long A-line coat
coat = lathe('coat', [(.27, .585), (.265, .6), (.245, .72), (.215, .86), (.18, 1.0), (.165, 1.1), (.172, 1.2), (.165, 1.27), (.13, 1.32), (.07, 1.345)], COAT, sy=.78)
coat.modifiers.new('so', 'SOLIDIFY').thickness = .01; apply_all(coat); P.append((coat, 'spine'))
hem = lathe('hem', [(.272, .585), (.272, .605)], COATD, cap_top=False, sy=.78); hem.modifiers.new('so', 'SOLIDIFY').thickness = .012; apply_all(hem); P.append((hem, 'spine'))
for i, z in enumerate((1.18, 1.06, .94, .82)):
    r = {1.18: .17, 1.06: .168, .94: .19, .82: .224}[z]
    P.append((sphere('btn%d' % i, .011, (.018, -r * .78 - .004, z), (1, .5, 1), BTN, 12, 6), 'spine'))
# lapel line
lap = cyl_between('placket', (0, -.212 * .78, .62), (0, -.165 * .78, 1.26), .006, .006, COATD, 8); P.append((lap, 'spine'))
# pockets
for s in (1, -1):
    pk = sphere('pocket', .045, (.13 * s, -.17, .8), (1, .15, .55), COATD, 16, 8); P.append((pk, 'spine'))

# neck, head
P.append((cyl_between('neck', (0, 0, 1.3), (0, 0, 1.42), .04, .038, SKIN), 'head'))
head = sphere('head', .108, (0, 0, 1.5), (1, .96, 1.06), SKIN, 48, 24); P.append((head, 'head'))
for s in (1, -1):
    P.append((sphere('ear', .02, (.104 * s, .005, 1.49), (.5, .8, 1), SKIN, 12, 8), 'head'))
# face (front is -Y)
for s in (1, -1):
    P.append((sphere('eye', .017, (.037 * s, -.095, 1.497), (.85, .45, 1.15), EYE, 20, 12), 'head'))
    P.append((sphere('shine', .0055, (.033 * s + .004, -.1035, 1.506), (1, .5, 1), SHINE, 10, 6), 'head'))
    P.append((sphere('blush', .02, (.058 * s, -.083, 1.465), (1.2, .3, .7), BLUSH, 16, 8), 'head'))
    br = cyl_between('brow', (.022 * s, -.1, 1.538), (.054 * s, -.093, 1.533), .0032, .0026, HAIR, 8); P.append((br, 'head'))
    lash = cyl_between('lash', (.022 * s, -.1, 1.507), (.054 * s, -.093, 1.512), .0025, .0025, EYE, 8); P.append((lash, 'head'))
P.append((sphere('nose', .009, (0, -.105, 1.474), (1, 1, .9), SKIN, 12, 8), 'head'))
P.append((sphere('mouth', .011, (0, -.1, 1.447), (1.4, .4, .55), LIP, 16, 8), 'head'))

# bob hair: shell with the face cut out, flared ends + bangs
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=28, radius=.122, location=(0, .006, 1.51))
hair = bpy.context.object; hair.name = 'hair'; hair.scale = (1.0, 1.0, 1.04); apply_all(hair); sel(hair); bpy.ops.object.transform_apply(location=True)
bm = bmesh.new(); bm.from_mesh(hair.data)
dele = [v for v in bm.verts if v.co.z < 1.395 or (v.co.y < -.035 and abs(v.co.x) < .078 and v.co.z < 1.545) or (v.co.y < -.06 and v.co.z < 1.43)]
bmesh.ops.delete(bm, geom=dele, context='VERTS')
for v in bm.verts:
    z = v.co.z
    if z < 1.49:
        k = 1 + (1.49 - z) * 1.1
        v.co.x *= k; v.co.y = (v.co.y - .006) * k + .006
    if v.co.y < -.035 and z < 1.6 and abs(v.co.x) < .09:  # bangs: jagged edge
        v.co.z -= .006 * (1 + math.sin(v.co.x * 160))
bm.to_mesh(hair.data); bm.free()
finish(hair, HAIR); hair.modifiers.new('so', 'SOLIDIFY').thickness = .012; hair.modifiers.new('s', 'SUBSURF').levels = 1; apply_all(hair)
P.append((hair, 'head'))

# star hair clip
me = bpy.data.meshes.new('star'); bm = bmesh.new(); vs = []
for i in range(10):
    r = .022 if i % 2 == 0 else .009; a = math.pi / 2 + i * math.pi / 5
    vs.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
f = bm.faces.new(vs); bmesh.ops.extrude_face_region(bm, geom=[f]);
for v in bm.verts:
    if v not in vs: v.co.y -= .006
bm.normal_update(); bm.to_mesh(me); bm.free()
star = bpy.data.objects.new('starclip', me); scn.collection.objects.link(star); finish(star, STAR, smooth=False)
star.location = (-.095, -.06, 1.575); star.rotation_euler = (0, 0, math.radians(-55)); bpy.context.view_layer.update(); apply_all(star); sel(star); bpy.ops.object.transform_apply(location=True)
P.append((star, 'head'))

# scarf (mint) + tail
bpy.ops.mesh.primitive_torus_add(major_radius=.078, minor_radius=.036, location=(0, -.005, 1.355), major_segments=32, minor_segments=12)
sc = bpy.context.object; sc.name = 'scarf'; sc.scale = (1.1, 1, 1); finish(sc, MINT); apply_all(sc); P.append((sc, 'spine'))
bpy.ops.mesh.primitive_cube_add(size=1, location=(.05, -.142, 1.21))
tail = bpy.context.object; tail.name = 'scarftail'; tail.scale = (.062, .022, .21); tail.rotation_euler = (math.radians(-8), 0, math.radians(6))
finish(tail, MINT); md = tail.modifiers.new('b', 'BEVEL'); md.width = .008; md.segments = 3; apply_all(tail); P.append((tail, 'spine'))
for i in range(5):
    P.append((cyl_between('fringe', (.026 + i * .0115, -.148, 1.106), (.026 + i * .0115, -.15, 1.08), .003, .003, MINT, 6), 'spine'))

# crossbody bag
bpy.ops.mesh.primitive_cube_add(size=1, location=(-.215, -.04, .92))
bag = bpy.context.object; bag.name = 'bag'; bag.scale = (.05, .13, .1); finish(bag, BAG); md = bag.modifiers.new('b', 'BEVEL'); md.width = .015; md.segments = 4; apply_all(bag); P.append((bag, 'spine'))
P.append((cyl_between('strap', (.12, -.132, 1.29), (-.2, -.152, .97), .007, .007, BAG, 8), 'spine'))

# arms: shoulder (±.185,1.27) elbow (±.215,1.03) wrist (±.228,.82)
for s, side in ((1, 'L'), (-1, 'R')):
    sh, el, wr = (.185 * s, 0, 1.27), (.215 * s, .005, 1.03), (.228 * s, -.01, .82)
    P.append((sphere('shoulder.' + side, .052, sh, m=COAT, seg=20, ring=10), 'upperarm.' + side))
    P.append((cyl_between('upper.' + side, sh, el, .05, .044, COAT), 'upperarm.' + side))
    P.append((sphere('elbow.' + side, .044, el, m=COAT, seg=16, ring=8), 'forearm.' + side))
    P.append((cyl_between('fore.' + side, el, wr, .044, .042, COAT), 'forearm.' + side))
    P.append((cyl_between('sleevecuff.' + side, (wr[0], wr[1], wr[2] + .02), (wr[0], wr[1], wr[2] - .005), .046, .046, COATD), 'forearm.' + side))
    P.append((sphere('mitten.' + side, .042, (wr[0], wr[1] - .005, wr[2] - .045), (.85, .7, 1.15), WHITE, 20, 12), 'forearm.' + side))
    P.append((sphere('thumb.' + side, .016, (wr[0] - .02 * s, wr[1] - .03, wr[2] - .03), (1, 1, 1.3), WHITE, 12, 6), 'forearm.' + side))

# ---------- armature ----------
arm_d = bpy.data.armatures.new('JinaRig'); rig = bpy.data.objects.new('Jina', arm_d); scn.collection.objects.link(rig)
sel(rig); bpy.ops.object.mode_set(mode='EDIT'); eb = arm_d.edit_bones
def bone(n, h, t, parent=None):
    b = eb.new(n); b.head = h; b.tail = t; b.roll = 0
    if parent: b.parent = eb[parent]
    return b
bone('root', (0, 0, 0), (0, 0, .1))
bone('hips', (0, 0, .62), (0, 0, .82), 'root')
bone('spine', (0, 0, .82), (0, 0, 1.3), 'hips')
bone('head', (0, 0, 1.36), (0, 0, 1.62), 'spine')
for s, side in ((1, 'L'), (-1, 'R')):
    bone('thigh.' + side, (.068 * s, 0, .64), (.068 * s, 0, .35), 'hips')
    bone('shin.' + side, (.068 * s, 0, .35), (.068 * s, 0, .085), 'thigh.' + side)
    bone('upperarm.' + side, (.185 * s, 0, 1.27), (.215 * s, .005, 1.03), 'spine')
    bone('forearm.' + side, (.215 * s, .005, 1.03), (.228 * s, -.01, .82), 'upperarm.' + side)
bpy.ops.object.mode_set(mode='OBJECT')

for o, b in P:
    mw = o.matrix_world.copy()
    o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = b
    bpy.context.view_layer.update(); o.matrix_world = mw

# ---------- animations ----------
rig.animation_data_create()
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'

def make_action(name, keys, loc=None):
    act = bpy.data.actions.new(name); act.use_fake_user = True
    rig.animation_data.action = act
    for pb in rig.pose.bones:
        pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    frames = sorted({f for b in keys.values() for f, _ in b} | ({f for f, _ in loc} if loc else set()))
    for f in frames:
        for bn, seq in keys.items():
            for ff, rot in seq:
                if ff == f:
                    rig.pose.bones[bn].rotation_euler = rot
                    rig.pose.bones[bn].keyframe_insert('rotation_euler', frame=f)
        if loc:
            for ff, l in loc:
                if ff == f:
                    rig.pose.bones['root'].location = l; rig.pose.bones['root'].keyframe_insert('location', frame=f)
    return act

def X(a): return (a, 0, 0)
walk = {
 'thigh.L': [(0, X(-.45)), (6, X(0)), (12, X(.4)), (18, X(0)), (24, X(-.45))],
 'thigh.R': [(0, X(.4)), (6, X(0)), (12, X(-.45)), (18, X(0)), (24, X(.4))],
 'shin.L': [(0, X(.08)), (6, X(.12)), (12, X(.35)), (18, X(.75)), (24, X(.08))],
 'shin.R': [(0, X(.35)), (6, X(.75)), (12, X(.08)), (18, X(.12)), (24, X(.35))],
 'upperarm.L': [(0, X(.38)), (12, X(-.38)), (24, X(.38))],
 'upperarm.R': [(0, X(-.38)), (12, X(.38)), (24, X(-.38))],
 'forearm.L': [(0, X(-.15)), (12, X(-.45)), (24, X(-.15))],
 'forearm.R': [(0, X(-.45)), (12, X(-.15)), (24, X(-.45))],
 'spine': [(0, (0, 0, .06)), (12, (0, 0, -.06)), (24, (0, 0, .06))],
 'head': [(0, (0, 0, -.05)), (12, (0, 0, .05)), (24, (0, 0, -.05))],
}
make_action('Walk', walk, loc=[(0, (0, 0, 0)), (6, (0, 0, .022)), (12, (0, 0, 0)), (18, (0, 0, .022)), (24, (0, 0, 0))])
idle = {
 'spine': [(0, X(0)), (36, X(-.025)), (72, X(0))],
 'head': [(0, (0, 0, 0)), (24, (.03, 0, .06)), (54, (-.01, 0, -.05)), (72, (0, 0, 0))],
 'upperarm.L': [(0, (0, 0, -.06)), (36, (0, 0, -.1)), (72, (0, 0, -.06))],
 'upperarm.R': [(0, (0, 0, .06)), (36, (0, 0, .1)), (72, (0, 0, .06))],
 'forearm.L': [(0, X(-.1)), (72, X(-.1))], 'forearm.R': [(0, X(-.1)), (72, X(-.1))],
}
make_action('Idle', idle)
make_action('PoseOpen', {'upperarm.L': [(0, (0, 0, -1.15))], 'upperarm.R': [(0, (0, 0, 1.15))], 'forearm.L': [(0, (0, 0, -.2))], 'forearm.R': [(0, (0, 0, .2))], 'head': [(0, (0, 0, .12))]})
make_action('PoseWave', {'upperarm.R': [(0, (0, 0, 2.55))], 'forearm.R': [(0, (0, 0, .35))], 'upperarm.L': [(0, (0, 0, -.08))], 'head': [(0, (0, .12, 0))]})
make_action('PoseV', {'upperarm.R': [(0, (-1.4, 0, .7))], 'forearm.R': [(0, (-1.3, 0, 0))], 'upperarm.L': [(0, X(-.3))], 'forearm.L': [(0, X(-1.2))], 'head': [(0, (0, -.15, 0))]})
rig.animation_data.action = None
for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
# stash every action on an NLA track so the exporter writes all of them
for act in bpy.data.actions:
    tr = rig.animation_data.nla_tracks.new(); tr.name = act.name; st = tr.strips.new(act.name, 0, act); tr.mute = True

bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
bpy.ops.export_scene.gltf(filepath=OUT + '.glb', export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_apply=True)
print('EXPORTED', OUT)
