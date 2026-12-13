import bpy, bmesh, math, random, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
MATS = {}
def mat(name, col, rough=.55, metal=0., emit=None, es=3.):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = es
    MATS[name] = m; return m
CREAM = mat('cream', 0xfbf3e6, .5); PINK = mat('pink', 0xf7a8c2, .5); ROSE = mat('rose', 0xe0577f, .5); MINT = mat('mint', 0x9fe0cc, .5)
GOLD = mat('gold', 0xe6b552, .3, .8); WOOD = mat('wood', 0xb07a4a, .7); MIRROR = mat('mirror', 0xcfe0f0, .08, 1.)
SKY = mat('skypanel', 0xbfe2ff, .5); BULB = mat('bulb', 0xfff0c8, .2, emit=0xffd890, es=6.); DARK = mat('dark', 0x2a1a14, .4)
HORSE_C = [mat('h_white', 0xfdfaf5, .35), mat('h_cream', 0xf6e8d2, .35), mat('h_blush', 0xfbe1e6, .35)]
SADDLE_C = [ROSE, MINT, mat('lilac', 0xc6b2f0, .5), mat('red', 0xd1263f, .45)]

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def cyl(name, r, d, loc, m, v=32, r2=None, rot=(0, 0, 0), cap=True):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot, end_fill_type='NGON' if cap else 'NOTHING')
    else: bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; fin(o, m, v > 12); apply(o); return o
def sph(name, r, loc, sc=(1, 1, 1), m=None, seg=16, ring=10, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = sc; fin(o, m); apply(o); return o
def seg(name, a, b, r1, r2, m, v=12):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r1, radius2=r2, depth=d.length, location=(a + b) / 2)
    o = bpy.context.object; o.name = name; o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    fin(o, m); apply(o); return o
def join(name, objs):
    sel(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name; o.data.name = name; return o
def parent(o, p):
    o.parent = p

FLOOR = .42
# ---------- static step ring ----------
st = [cyl('step', 4.05, .14, (0, 0, .07), CREAM, 64), cyl('steptrim', 4.07, .03, (0, 0, .155), GOLD, 64, cap=False)]
static = join('carousel_static', st)

rotor = bpy.data.objects.new('rotor', None); scn.collection.objects.link(rotor)
parts = []
# platform: drum with painted panels + gold scallops, wooden floor
parts.append(cyl('drum', 3.85, .28, (0, 0, .28), PINK, 64))
parts.append(cyl('floor', 3.8, .02, (0, 0, FLOOR), WOOD, 64))
for i in range(24):
    a = i / 24 * 6.283
    parts.append(sph('drumgem', .07, (math.cos(a) * 3.86, math.sin(a) * 3.86, .28), (1, 1, 1), GOLD, 10, 6))
parts.append(cyl('drumtrim', 3.88, .035, (0, 0, .4), GOLD, 64, cap=False)); parts.append(cyl('drumtrim2', 3.88, .035, (0, 0, .17), GOLD, 64, cap=False))
# centre column: painted + mirror panels
parts.append(cyl('column', .62, 3.26, (0, 0, FLOOR + 1.63), CREAM, 16, cap=False))
for i in range(8):
    a = (i + .5) / 8 * 6.283; c = Vector((math.cos(a) * .6, math.sin(a) * .6, FLOOR + 1.6))
    bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(0, 0, a)); p = bpy.context.object; p.scale = (.03, .34, 1.6)
    fin(p, MIRROR if i % 2 else SKY, False); apply(p); parts.append(p)
    bpy.ops.mesh.primitive_cube_add(size=1, location=c * 1.01, rotation=(0, 0, a)); f = bpy.context.object; f.scale = (.035, .4, 1.7); fin(f, GOLD, False)
    m = f.modifiers.new('w', 'WIREFRAME'); m.thickness = .03; apply(f); parts.append(f)
# canopy: striped cone roof + scalloped valance + crown
RTOP, RV, ZV = 4.3, 4.3, FLOOR + 3.45
bm = bmesh.new(); N = 32
top = bm.verts.new((0, 0, ZV + 1.55)); ring = [bm.verts.new((math.cos(i / N * 6.283) * RTOP, math.sin(i / N * 6.283) * RTOP, ZV + .45)) for i in range(N)]
for i in range(N): bm.faces.new((top, ring[i], ring[(i + 1) % N]))
me = bpy.data.meshes.new('roof'); bm.to_mesh(me); bm.free(); roof = bpy.data.objects.new('roof', me); scn.collection.objects.link(roof)
roof.data.materials.append(PINK); roof.data.materials.append(CREAM)
for i, p in enumerate(roof.data.polygons): p.material_index = i % 2
md = roof.modifiers.new('so', 'SOLIDIFY'); md.thickness = .05; apply(roof); parts.append(roof)
parts.append(cyl('valance', RV, .5, (0, 0, ZV + .2), CREAM, 64, cap=False)); parts.append(cyl('ceiling', RV - .02, .01, (0, 0, ZV + .02), PINK, 64))
for i in range(32):  # painted medallions + scallops
    a = (i + .5) / 32 * 6.283
    parts.append(sph('medal', .11, (math.cos(a) * (RV + .01), math.sin(a) * (RV + .01), ZV + .22), (1, 1, 1), MINT if i % 2 else ROSE, 12, 8))
    parts.append(sph('scallop', .22, (math.cos(a) * (RV + .005), math.sin(a) * (RV + .005), ZV - .05), (.25, .25, .5), PINK, 12, 8, (0, 0, a)))
parts.append(cyl('valtrim', RV + .03, .04, (0, 0, ZV + .43), GOLD, 64, cap=False)); parts.append(cyl('valtrim2', RV + .03, .04, (0, 0, ZV - .01), GOLD, 64, cap=False))
for i in range(16):  # roof ribs
    a = i / 16 * 6.283
    parts.append(seg('rib', (math.cos(a) * RTOP, math.sin(a) * RTOP, ZV + .48), (0, 0, ZV + 1.57), .03, .015, GOLD, 6))
parts.append(cyl('crownbase', .5, .3, (0, 0, ZV + 1.65), CREAM, 24)); parts.append(sph('dome', .42, (0, 0, ZV + 1.8), (1, 1, .9), PINK, 24, 12))
parts.append(sph('finial', .12, (0, 0, ZV + 2.25), (1, 1, 1), GOLD, 16, 8)); parts.append(seg('flagpole', (0, 0, ZV + 2.3), (0, 0, ZV + 2.9), .015, .012, GOLD, 6))
bpy.ops.mesh.primitive_plane_add(size=1, location=(.2, 0, ZV + 2.75)); fl = bpy.context.object; fl.scale = (.4, 1, .22); fl.rotation_euler = (math.pi / 2, 0, 0); fin(fl, ROSE, False); apply(fl); parts.append(fl)
canopy_static = join('canopy', parts); parent(canopy_static, rotor)

# bulbs (emissive), kept as one mesh on the rotor
bl = []
for i in range(64):
    a = i / 64 * 6.283
    bl.append(sph('b', .045, (math.cos(a) * (RV + .06), math.sin(a) * (RV + .06), ZV + .02), (1, 1, 1), BULB, 8, 6))
for i in range(16):
    a = i / 16 * 6.283
    for k in range(1, 6):
        t = k / 6; bl.append(sph('b', .035, (math.cos(a) * RTOP * (1 - t) * 1.01, math.sin(a) * RTOP * (1 - t) * 1.01, ZV + .5 + 1.1 * t), (1, 1, 1), BULB, 8, 6))
for i in range(40):
    a = i / 40 * 6.283; bl.append(sph('b', .04, (math.cos(a) * 3.87, math.sin(a) * 3.87, .41), (1, 1, 1), BULB, 8, 6))
bulbs = join('bulbs', bl); parent(bulbs, rotor)

# ---------- horse (built facing +X, origin at the pole on the floor) ----------
def horse(variant):
    body_m = HORSE_C[variant % 3]; sad = SADDLE_C[variant % 4]; ps = []
    ps.append(sph('body', 1, (0, 0, 1.12), (.55, .2, .23), body_m, 24, 14))
    ps.append(sph('chest', 1, (.33, 0, 1.17), (.22, .19, .22), body_m, 20, 12))
    ps.append(sph('rump', 1, (-.33, 0, 1.15), (.24, .2, .23), body_m, 20, 12))
    ps.append(seg('neck', (.38, 0, 1.22), (.62, 0, 1.62), .13, .085, body_m, 16))
    ps.append(sph('head', 1, (.78, 0, 1.6), (.22, .085, .1), body_m, 20, 12, (0, .55, 0)))
    ps.append(sph('muzzle', 1, (.92, 0, 1.5), (.08, .075, .075), body_m, 14, 8))
    for s in (1, -1):
        ps.append(seg('ear', (.66, .045 * s, 1.72), (.64, .055 * s, 1.84), .025, .004, body_m, 8))
        ps.append(sph('eye', .018, (.8, .07 * s, 1.63), (1, .6, 1), DARK, 10, 6))
        # galloping legs: front reach, hind push
        ps.append(seg('fl1', (.32, .09 * s, 1.02), (.55, .09 * s, .86), .055, .04, body_m)); ps.append(seg('fl2', (.55, .09 * s, .86), (.47, .09 * s, .66), .04, .03, body_m))
        ps.append(sph('fh', .042, (.47, .09 * s, .64), (1, 1, .8), GOLD, 10, 6))
        ps.append(seg('hl1', (-.36, .09 * s, 1.02), (-.55, .09 * s, .82), .065, .042, body_m)); ps.append(seg('hl2', (-.55, .09 * s, .82), (-.78, .09 * s, .72), .042, .03, body_m))
        ps.append(sph('hh', .042, (-.8, .09 * s, .71), (1, 1, .8), GOLD, 10, 6))
        ps.append(seg('rein', (.86, .07 * s, 1.52), (.25, .1 * s, 1.3), .008, .008, GOLD, 6))
    for k in range(9):  # flowing mane
        t = k / 8; p = Vector((.4, 0, 1.3)).lerp(Vector((.66, 0, 1.72)), t)
        ps.append(sph('mane', .07 - t * .02, (p.x - .05, 0, p.z + .05), (1.2, .45, .8), GOLD if variant % 2 else sad, 10, 6, (0, -.6, 0)))
    ps.append(seg('tail', (-.6, 0, 1.2), (-.92, 0, .92), .07, .02, GOLD if variant % 2 else sad, 10))
    ps.append(sph('saddle', 1, (-.02, 0, 1.33), (.24, .21, .07), sad, 20, 10))
    ps.append(sph('blanket', 1, (-.02, 0, 1.28), (.3, .225, .05), CREAM, 20, 10))
    ps.append(seg('saddletrim', (-.02, -.22, 1.29), (-.02, .22, 1.29), .015, .015, GOLD, 8))
    for s in (1, -1): ps.append(sph('stirrup', .035, (0, .23 * s, 1.0), (1, .3, 1), GOLD, 10, 6))
    for k in range(6):  # gem studs on the bridle/breast collar
        a = k / 5 * math.pi; ps.append(sph('stud', .022, (.42 + math.cos(a) * .02, math.sin(a - math.pi / 2) * .2, 1.17 + math.sin(a) * .06), (1, 1, 1), sad, 8, 6))
    h = join('horsemesh%d' % variant, ps); return h.data
HM = [horse(v) for v in range(4)]

def pole_mesh():
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.035, depth=3.4, location=(0, 0, FLOOR + 1.7))
    o = bpy.context.object; apply(o); bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > .5], cuts=60)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x); k = 1 + .22 * math.sin(a * 3 + v.co.z * 22); v.co.x *= k; v.co.y *= k
    bm.to_mesh(o.data); bm.free(); fin(o, GOLD); return o.data
PM = pole_mesh(); bpy.data.objects.remove(bpy.data.objects[[o.name for o in bpy.data.objects if o.data == PM][0]]) if False else None

hi = 0
for ring_r, n, off in ((3.05, 10, 0), (1.95, 6, .5)):
    for i in range(n):
        a = (i + off) / n * 6.283
        loc = (math.cos(a) * ring_r, math.sin(a) * ring_r, FLOOR - .35)
        h = bpy.data.objects.new('horse_%02d' % hi, HM[hi % 4]); scn.collection.objects.link(h)
        h.location = loc; h.rotation_euler = (0, 0, a + math.pi / 2); parent(h, rotor)
        p = bpy.data.objects.new('pole_%02d' % hi, PM); scn.collection.objects.link(p); p.location = (loc[0], loc[1], 0); parent(p, rotor)
        hi += 1
# remove leftover pole template object
for o in list(scn.objects):
    if o.type == 'MESH' and o.data == PM and not o.name.startswith('pole_'): bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('CAROUSEL', hi, 'horses')
