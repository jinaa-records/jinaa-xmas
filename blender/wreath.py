import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def mat(name, col, rough=.7, metal=0., sheen=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m
NEED1 = mat('wr_needle', 0x1f5a3c, .75); NEED2 = mat('wr_needle2', 0x2f7a4c, .7); FIR = mat('wr_fir', 0x3d8a5a, .8)
BERRY = mat('wr_berry', 0xc81830, .25); CONE = mat('wr_cone', 0x6a4226, .85); BOW = mat('wr_bow', 0xb3122a, .45)
GOLD = mat('wr_gold', 0xe2b04e, .3, .75); SNOW = mat('wr_snow', 0xf6f8ff, .9)

R0, RW = .26, .075        # ring radius, ring half-width
# coordinates: x right, z up, -y = front (towards viewer)
def ringpt(a, r=R0): return Vector((math.cos(a) * r, 0, math.sin(a) * r))

def needle_sprig(base, d, length, out):
    # one sprig: thin stem with ~10 pairs of needles (flat tapered quads)
    bm = out
    side = d.cross(Vector((0, -1, 0))).normalized()
    if side.length < .1: side = Vector((1, 0, 0))
    n = 6
    for i in range(n):
        t = (i + .5) / n; p = base + d * (length * t)
        nl = .05 * (1 - .45 * t)
        for s in (-1, 1):
            tip = p + (side * s * .8 + d * .5).normalized() * nl + Vector((0, random.uniform(-.012, .006), 0))
            w = side * .005
            v = [bm.verts.new(p - w), bm.verts.new(p + w), bm.verts.new(tip)]
            bm.faces.new(v)
    # stem
    a = bm.verts.new(base); b = bm.verts.new(base + d * length); c = bm.verts.new(base + d * length * .5 + Vector((0, -.004, .004)))
    bm.faces.new([a, b, c])

def build_needles(mat_, count, seed, rr=1.0):
    random.seed(seed); bm = bmesh.new()
    for i in range(count):
        a = random.uniform(0, 2 * math.pi); r = R0 + random.uniform(-RW, RW) * .8
        base = ringpt(a, r) + Vector((0, random.uniform(-.065, .0), 0))
        # direction: mostly tangential (clockwise flow) + outward/forward jitter
        tang = Vector((-math.sin(a), 0, math.cos(a)))
        d = (tang * .9 + (base - ringpt(a)).normalized() * random.uniform(-.4, .6) + Vector((0, random.uniform(-.6, .1), 0))).normalized()
        needle_sprig(base, d, random.uniform(.08, .13) * rr, bm)
    me = bpy.data.meshes.new('n'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('n', me); scn.collection.objects.link(o); o.data.materials.append(mat_); return o

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
def join(name, objs, m, smooth=True):
    sel(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o

# --- core (dark backing ring so no gaps show) ---
bpy.ops.mesh.primitive_torus_add(major_radius=R0, minor_radius=.05, major_segments=32, minor_segments=8, rotation=(math.pi / 2, 0, 0)); core = bpy.context.object; apply(core)
bm = bmesh.new(); bm.from_mesh(core.data)
for v in bm.verts:
    a = math.atan2(v.co.z, v.co.x); k = 1 + .12 * math.sin(a * 23) + .08 * math.sin(a * 41 + 1)
    c = Vector((math.cos(a) * R0, 0, math.sin(a) * R0)); v.co = c + (v.co - c) * k
bm.to_mesh(core.data); bm.free()
core = join('wr_core', [core], mat('wr_coremat', 0x163f2b, .9))
n1 = build_needles(NEED1, 220, 1); n1.name = 'wr_needle'
n2 = build_needles(NEED2, 160, 2, .9); n2.name = 'wr_needle2'
# berries in clusters of 3
random.seed(5); bs = []
for k in range(8):
    a = k / 8 * 2 * math.pi + .35
    c = ringpt(a, R0 + random.uniform(-.03, .03)) + Vector((0, -.088, 0))
    for j in range(3):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.017, segments=10, ring_count=7, location=c + Vector((math.cos(j * 2.1) * .02, 0, math.sin(j * 2.1) * .02)))
        bs.append(bpy.context.object); apply(bs[-1])
berry = join('wr_berry', bs, BERRY)

# pine cones (scaled spheres with scale rings)
cs = []
for k in range(5):
    a = k / 5 * 2 * math.pi + 1.1; c = ringpt(a, R0) + Vector((0, -.08, 0))
    for j in range(5):
        t = j / 4
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=.026 * (1 - .55 * t) + .006, radius2=.006, depth=.02, location=c + Vector((math.cos(a + 1.57) * (t - .5) * .06, 0, math.sin(a + 1.57) * (t - .5) * .06)),
                                        rotation=(0, 0, 0))
        o = bpy.context.object; o.rotation_euler = (0, -(a + 1.57), 0); o.rotation_euler.rotate_axis('X', 0); apply(o); cs.append(o)
cone = join('wr_cone', cs, CONE, False)

# gold baubles
gs = []
for k in range(6):
    a = k / 6 * 2 * math.pi + .9; c = ringpt(a, R0 + .035) + Vector((0, -.085, 0))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.022, segments=12, ring_count=8, location=c); gs.append(bpy.context.object); apply(gs[-1])
gold = join('wr_gold', gs, GOLD)

# velvet ribbon bow at the bottom: two curved loops + knot + two notched tails
def loop(sign):
    pts = []
    bm = bmesh.new(); prev = None
    for i in range(17):
        t = i / 16; ang = t * 2 * math.pi
        x = sign * (.075 * (1 - math.cos(ang)) * .9); z = .045 * math.sin(ang) + .02 * (1 - math.cos(ang)) * .3
        y = -.08 - .02 * math.sin(ang * .5)
        c = Vector((x, y, z - R0 - .01))
        w = Vector((0, .032, 0)).lerp(Vector((0, 0, .03)), .3)
        a = bm.verts.new(c - Vector((0, .0, .022))); b = bm.verts.new(c + Vector((0, .0, .022)))
        if prev: bm.faces.new([prev[0], prev[1], b, a])
        prev = (a, b)
    me = bpy.data.meshes.new('l'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('l', me); scn.collection.objects.link(o)
    sm = o.modifiers.new('s', 'SOLIDIFY'); sm.thickness = .006; sel(o); bpy.ops.object.modifier_apply(modifier='s'); return o
parts = [loop(1), loop(-1)]
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -.085, -R0 - .01)); k = bpy.context.object; k.scale = (.03, .02, .04)
bv = k.modifiers.new('b', 'BEVEL'); bv.width = .008; bv.segments = 3; sel(k); bpy.ops.object.modifier_apply(modifier='b'); apply(k); parts.append(k)
for s in (-1, 1):
    bm = bmesh.new(); vs = []
    p0 = Vector((s * .01, -.082, -R0 - .03)); p1 = Vector((s * .06, -.075, -R0 - .17)); w = .02
    q = [p0 + Vector((-w, 0, 0)), p0 + Vector((w, 0, 0)), p1 + Vector((w * 1.1, 0, 0)), p1 + Vector((0, 0, .022)), p1 + Vector((-w * 1.1, 0, 0))]
    vv = [bm.verts.new(x) for x in q]; bm.faces.new(vv)
    me = bpy.data.meshes.new('t'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('t', me); scn.collection.objects.link(o)
    sm = o.modifiers.new('s', 'SOLIDIFY'); sm.thickness = .006; sel(o); bpy.ops.object.modifier_apply(modifier='s'); parts.append(o)
bow = join('wr_bow', parts, BOW)

# a little snow on the top
bpy.ops.mesh.primitive_torus_add(major_radius=R0, minor_radius=.03, major_segments=32, minor_segments=6, location=(0, -.01, .028), rotation=(math.pi / 2, 0, 0)); sn = bpy.context.object; apply(sn)
bm = bmesh.new(); bm.from_mesh(sn.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < R0 * .55], context='VERTS')
for v in bm.verts: v.co.y += random.uniform(-.006, .006); v.co.z += .012
bm.to_mesh(sn.data); bm.free()
snow = join('wr_snow', [sn], SNOW)

bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('WREATH ok')
