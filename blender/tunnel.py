import bpy, bmesh, math, random, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(9)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
# game coords: x right, y up, z forward(-). Blender: (x, -z_game, y_game)
def G(x, y, z): return Vector((x, -z, y))

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def mat(name, col, rough=.4, metal=0., emit=None, es=4., vcol=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = es
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    return m
CANDY = mat('candy', 0xffffff, .18, vcol=True); PEPP = mat('peppermint', 0xffffff, .22, vcol=True)
PINE = mat('pine', 0x23704a, .8); RED = mat('ribbon', 0xd1263f, .35); GOLD = mat('gold', 0xe6b552, .3, .8)
SNOW = mat('snow', 0xf4f7ff, .9); BULB = mat('bulb', 0xfff0c8, .2, emit=0xffd890, es=6); BULBR = mat('bulbred', 0xff8a9a, .2, emit=0xff5070, es=5)
MINTW = mat('wrapmint', 0x9fe6cf, .3); PINKW = mat('wrappink', 0xffa6c4, .3); STICK = mat('stick', 0xfdfaf5, .4)
RED_C, WHITE_C = (*lin(0xe02a44), 1), (*lin(0xfff8f4), 1)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def join(name, objs):
    objs = [o for o in objs if o]
    sel(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.data.name = name; return o
def sph(r, loc, m, sc=(1, 1, 1), seg=12, ring=8):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=loc)
    o = bpy.context.object; o.scale = sc; fin(o, m); apply(o); return o

def tube(path, r, m, nr=14, stripes=None, twist=2.2, cap=True):
    """sweep a circle along path; stripes = helical candy stripes via vertex colours"""
    bm = bmesh.new(); cl = bm.loops.layers.color.new('Col'); rings = []; s = 0; prev = None
    up0 = Vector((0, 0, 1))
    for i, p in enumerate(path):
        if prev is not None: s += (p - prev).length
        prev = p
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n = up0 - t * up0.dot(t)
        if n.length < 1e-3: n = Vector((1, 0, 0)) - t * t.x
        n.normalize(); b = t.cross(n)
        rr = r(i / (len(path) - 1)) if callable(r) else r
        ring = []
        for k in range(nr):
            a = k / nr * 6.2832
            v = bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * rr); v[bm.verts.layers.float.new('u') if False else None] if False else None
            ring.append((v, a, s))
        rings.append(ring)
    def colr(a, s):
        if not stripes: return WHITE_C
        ph = (s * stripes + a / 6.2832 * twist) % 1.0
        return RED_C if ph < .42 else WHITE_C
    for A, B in zip(rings, rings[1:]):
        for k in range(nr):
            q = [A[k], A[(k + 1) % nr], B[(k + 1) % nr], B[k]]
            f = bm.faces.new([x[0] for x in q])
            for lp, x in zip(f.loops, q): lp[cl] = colr(x[1], x[2])
    if cap:
        for R_, rev in ((rings[0], True), (rings[-1], False)):
            vs = [x[0] for x in R_]; f = bm.faces.new(vs[::-1] if rev else vs)
            for lp in f.loops: lp[cl] = WHITE_C
    me = bpy.data.meshes.new('tube'); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('tube', me); scn.collection.objects.link(o); fin(o, m); return o

Z0, Z1, N = -185.0, -206.6, 14
ARCH_R, TUBE_R = 2.9, .17
arches, bulbs, bulbsr, bows, gold, propL, garL = [], [], [], [], [], [], []
zs = [Z0 + (Z1 - Z0) * i / (N - 1) for i in range(N)]
for j, z in enumerate(zs):
    path = [G(math.cos(math.pi * t) * ARCH_R, math.sin(math.pi * t) * ARCH_R, z) for t in [i / 180 for i in range(181)]]
    path = [G(ARCH_R, -.05, z)] + path + [G(-ARCH_R, -.05, z)]
    arches.append(tube(path, TUBE_R, CANDY, 12, stripes=2.2, twist=1.0))
    for i in range(15):
        a = i / 14 * math.pi; p = G(math.cos(a) * ARCH_R, math.sin(a) * ARCH_R, z + .2)
        (bulbs if i % 2 == 0 else bulbsr).append(sph(.055, p, BULB if i % 2 == 0 else BULBR, seg=8, ring=6))
    # bow on top of every other arch, gold bell on the others
    top = G(0, ARCH_R + .02, z + .19)
    if j % 2 == 0:
        bows += [sph(.16, top + Vector((-.17, 0, .03)), RED, (1.2, .45, .75)), sph(.16, top + Vector((.17, 0, .03)), RED, (1.2, .45, .75)), sph(.08, top, RED, (1, .7, 1))]
        for s in (-1, 1):
            bpy.ops.mesh.primitive_cube_add(size=1, location=top + Vector((.07 * s, 0, -.28))); t_ = bpy.context.object; t_.scale = (.07, .02, .42); t_.rotation_euler = (0, .25 * s, 0); fin(t_, RED); apply(t_); bows.append(t_)
    else:
        gold += [sph(.12, top + Vector((0, 0, -.18)), GOLD), sph(.03, top + Vector((0, 0, -.3)), GOLD)]
    # snow mound at each foot
    for s in (-1, 1):
        propL.append(sph(.32, G(s * ARCH_R, .02, z), SNOW, (1, 1, .45), 14, 8))

# pine garland along the crown with swags + berries
gp = []
for i in range(len(zs) - 1):
    for k in range(12):
        t = k / 12; z = zs[i] + (zs[i + 1] - zs[i]) * t
        gp.append(G(0, ARCH_R + .12 - .28 * math.sin(t * math.pi), z))
gp.append(G(0, ARCH_R + .12, zs[-1]))
gar = tube(gp, .085, PINE, 10)
bm = bmesh.new(); bm.from_mesh(gar.data)
for v in bm.verts: v.co += Vector((random.uniform(-.03, .03), random.uniform(-.03, .03), random.uniform(-.03, .03)))
bm.to_mesh(gar.data); bm.free()
berries = [sph(.04, gp[i] + Vector((random.uniform(-.1, .1), random.uniform(-.1, .1), random.uniform(-.06, .08))), RED, seg=8, ring=6) for i in range(0, len(gp), 2)]
# side garlands (lower swags along both walls)
for s in (-1, 1):
    sp = []
    for i in range(len(zs) - 1):
        for k in range(10):
            t = k / 10; z = zs[i] + (zs[i + 1] - zs[i]) * t; a = math.radians(48)
            sp.append(G(s * math.cos(a) * (ARCH_R + .08), math.sin(a) * (ARCH_R + .08) - .3 * math.sin(t * math.pi), z))
    garL.append(tube(sp, .08, PINE, 8))

# peppermint discs lining the path (pinwheel swirl)
def peppermint(loc, r=.33, upright=False, rotz=0.):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=.09, end_fill_type='TRIFAN', location=loc, rotation=(math.pi / 2, 0, rotz) if upright else (0, 0, rotz))
    o = bpy.context.object; me = o.data; cl = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
    for p in me.polygons:
        c = p.center; a = math.atan2(c.y, c.x)
        red = (int((a + math.pi) / (2 * math.pi) * 12) % 2 == 0) and p.normal.length > 0
        for li in p.loop_indices: cl.data[li].color = RED_C if red else WHITE_C
    fin(o, PEPP); apply(o); return o
pep = []
for i, z in enumerate([Z0 + .85 + k * 1.7 for k in range(13)]):
    for s in (-1, 1): pep.append(peppermint(G(s * 2.05, .05, z), .3, False, i * .4))
# entrance + exit: giant hooked candy canes, lollipops, wrapped candies
props = []
for zc, facing in ((Z0 + 1.4, 1), (Z1 - 1.4, -1)):
    for s in (-1, 1):
        x = s * 3.6; hp = [G(x, y, zc) for y in [i * .04 for i in range(101)]]
        hp += [G(x - s * .45 + s * .45 * math.cos(a), 4.0 + .45 * math.sin(a), zc) for a in [i / 50 * math.pi for i in range(1, 51)]]
        hp.append(G(x - s * .9, 3.6, zc))
        props.append(tube(hp, .16, CANDY, 14, stripes=2.0, twist=1.0))
        propL.append(sph(.45, G(x, .05, zc), SNOW, (1, 1, .4), 14, 8))
        # lollipop
        lx = s * 4.6
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=.05, depth=2.2, location=G(lx, 1.1, zc - facing * .6)); st = bpy.context.object; fin(st, STICK); apply(st); propL.append(st)
        props.append(peppermint(G(lx, 2.35, zc - facing * .6), .62, True, 0))
        # wrapped candies on the snow
        for k in range(2):
            c = G(s * (3.0 + k * .7), .18, zc + facing * (.9 + k * .4)); wm = MINTW if (k + (s > 0)) % 2 else PINKW
            propL.append(sph(.17, c, wm, (1.3, 1, 1)))
            for e in (-1, 1):
                bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.15, radius2=.02, depth=.22, location=c + Vector((e * .3, 0, 0)), rotation=(0, -e * math.pi / 2, 0)); w = bpy.context.object; fin(w, wm); apply(w); propL.append(w)

objs = {
 'tunnel_candy': join('tunnel_candy', arches[:] + props + pep),
 'tunnel_garland': join('tunnel_garland', [gar] + garL),
 'tunnel_props': join('tunnel_props', propL),
 'tunnel_bulbs': join('tunnel_bulbs', bulbs),
 'tunnel_bulbs_red': join('tunnel_bulbs_red', bulbsr),
 'tunnel_bows': join('tunnel_bows', bows + berries),
 'tunnel_gold': join('tunnel_gold', gold),
}
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_vertex_color='ACTIVE')
print('TUNNEL', {k: len(v.data.polygons) for k, v in objs.items()})
