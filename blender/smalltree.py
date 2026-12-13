import bpy, bmesh, math, random, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene; col = scn.collection

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def mat(name, hexcol, rough=.6, metal=0., emit=None, es=4., vcol=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(hexcol), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = es
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    m.use_backface_culling = False; return m
NEEDLE = mat('needle', 0xffffff, .8, vcol=True); CORE = mat('core', 0x0e2c1c, .95); BARK = mat('bark', 0x4a3020, .9)
GOLD = mat('gold', 0xe8b54a, .3, .8); WOODW = mat('planter', 0xf6efe4, .7); RED = mat('ribbon', 0xd1263f, .4); SNOW = mat('snow', 0xf4f7ff, .9)
SOCKET = mat('socket', 0x1d3a26, .5); WIRE = mat('wire', 0x173022, .6)
BW = mat('bulb_warm', 0xfff0c8, .2, emit=0xffd890, es=6); BC = {k: mat('bulb_' + k, v, .2, emit=v, es=5) for k, v in [('red', 0xff4a64), ('green', 0x5ce08a), ('blue', 0x6aa8ff), ('gold', 0xffc844), ('pink', 0xff8fc0)]}
BICE = mat('bulb_ice', 0xe8f4ff, .2, emit=0xbfe0ff, es=6)
ORN = [mat('o_' + k, v, .2, m) for k, v, m in [('red', 0xd1263f, .3), ('gold', 0xe8b54a, .8), ('pink', 0xff9fbf, .3), ('mint', 0x8fe6cf, .3), ('silver', 0xe8eaf2, .8)]]

def branch_mesh(name, snow=False):
    bm = bmesh.new(); cl = bm.loops.layers.color.new('Col')
    dark, mid, tip, wh = lin(0x1c4a32), lin(0x2f7048), lin(0x74b06a), lin(0xf2f6ff)
    def tri(a, b, c, ca, cb, cc):
        f = bm.faces.new((bm.verts.new(a), bm.verts.new(b), bm.verts.new(c)))
        for lp, x in zip(f.loops, (ca, cb, cc)): lp[cl] = (*x, 1)
    tri((0, .025, 0), (0, -.025, 0), (1, 0, 0), dark, dark, mid)
    for layer, (zo, ang0, n) in enumerate(((0, 52, 8), (.04, 40, 6))):
        for i in range(n):
            t = (i + .7) / (n + .4); L = .34 * (1 - t) ** .7 + .08
            for s in (1, -1):
                a = math.radians(ang0 + random.uniform(-8, 8)) * s; base = Vector((t, 0, zo)); d = Vector((math.cos(a), math.sin(a), 0)); nr = Vector((-d.y, d.x, 0))
                tp = base + d * L; c_tip = wh if (snow and layer == 1) else (tip if t > .5 or layer else mid)
                tri(base + nr * .03, base - nr * .03, tp, dark, dark, c_tip)
    for v in bm.verts: v.co.z -= .28 * v.co.x ** 2
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(NEEDLE); return me
BR = branch_mesh('br'); BRS = branch_mesh('br_snow', True)

def link(name, me, root, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = sc; o.parent = root; return o
def prim(op, root, m, **kw):
    getattr(bpy.ops.mesh, op)(**kw); o = bpy.context.object; o.data.materials.append(m); o.parent = root
    for p in o.data.polygons: p.use_smooth = True
    return o
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=7, radius=1); t = bpy.context.object; BULB_ME = {}
for k, m in list(BC.items()) + [('warm', BW), ('ice', BICE)]:
    me = t.data.copy(); me.materials.clear(); me.materials.append(m); BULB_ME[k] = me
bpy.data.objects.remove(t)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1, depth=1); t = bpy.context.object; SOCK_ME = t.data; SOCK_ME.materials.append(SOCKET); bpy.data.objects.remove(t)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1); t = bpy.context.object; ORN_ME = []
for m in ORN:
    me = t.data.copy(); me.materials.clear(); me.materials.append(m); [setattr(p, 'use_smooth', True) for p in me.polygons]; ORN_ME.append(me)
bpy.data.objects.remove(t)

def tree(rootname, base, H, R0, village):
    root = bpy.data.objects.new(rootname, None); col.objects.link(root)
    def R(h): return max(0., R0 * (1 - (h - base) / H) ** 1.05)
    top = base + H
    prim('primitive_cone_add', root, BARK, vertices=10, radius1=.07, radius2=.02, depth=H, location=(0, 0, base + H / 2 - .1))
    prim('primitive_cone_add', root, CORE, vertices=14, radius1=R0 * .3, radius2=.02, depth=H * .9, location=(0, 0, base + H * .45))
    k = 0; h = base + .08
    while h < top - .05:
        r = R(h); n = max(5, int(2 * math.pi * max(r, .1) / .17))
        for i in range(n):
            a = i / n * 6.283 + k * 2.4 + random.uniform(-.15, .15); L = max(.14, r * random.uniform(1.0, 1.15))
            link('br', BRS if village and random.random() < .7 else BR, root, (0, 0, h), (random.uniform(-.2, .2), math.radians(random.uniform(4, 16)), a), (L, L * 1.15, L * .8))
        k += 1; h += .085
    for i in range(4):
        link('br', BRS if village else BR, root, (0, 0, top - .05), (0, math.radians(-55), i * 1.57), (.2, .2, .2))
    # spiral string lights: socket + bulb, plus a thin wire
    turns, NB = 4.5, 46; wire = []
    for j in range(NB + 1):
        u = j / NB; hh = base + .1 + (H - .3) * u; a = u * turns * 6.283; rr = R(hh) * .88 + .02
        p = Vector((math.cos(a) * rr, math.sin(a) * rr, hh)); wire.append(p)
        if j < NB:
            kname = 'ice' if village else (['warm', 'red', 'warm', 'gold', 'warm', 'green', 'warm', 'pink', 'warm', 'blue'][j % 10])
            outw = Vector((math.cos(a), math.sin(a), 0))
            link('sock', SOCK_ME, root, p + outw * .012, (math.pi / 2 - .5, 0, a + math.pi / 2), (.011, .011, .02))
            link('bulb_' + kname, BULB_ME[kname], root, p + outw * .035 + Vector((0, 0, .008)), (0, -.5, a), (.019, .019, .028))
    cu = bpy.data.curves.new('wire', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .004; sp = cu.splines.new('POLY'); sp.points.add(len(wire) - 1)
    for i, p in enumerate(wire): sp.points[i].co = (*p, 1)
    w = bpy.data.objects.new('wire', cu); col.objects.link(w); w.data.materials.append(WIRE); w.parent = root
    if not village:
        for i in range(20):  # ornaments
            hh = random.uniform(base + .15, top - .35); a = random.uniform(0, 6.283); rr = R(hh) * .85; s = random.uniform(.035, .05)
            link('orn', ORN_ME[i % 5], root, (math.cos(a) * rr, math.sin(a) * rr, hh - .03), (0, 0, 0), (s, s, s))
        # gold bead garland
        cu = bpy.data.curves.new('gar', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .012; sp = cu.splines.new('POLY'); NN = 120; sp.points.add(NN - 1)
        for j in range(NN):
            u = j / (NN - 1); hh = base + .2 + (H - .5) * u; a = u * 3 * 6.283 + 1.6; rr = R(hh) * .86
            sp.points[j].co = (math.cos(a) * rr, math.sin(a) * rr, hh - .05 * abs(math.sin(u * 3 * 6.283 * 2)), 1)
        g = bpy.data.objects.new('garland', cu); col.objects.link(g); g.data.materials.append(GOLD); g.parent = root
        # star topper
        bm = bmesh.new(); vs = []
        for i in range(10):
            r = .11 if i % 2 == 0 else .045; a = math.pi / 2 + i * math.pi / 5; vs.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
        f = bm.faces.new(vs); ex = bmesh.ops.extrude_face_region(bm, geom=[f])
        for v in [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y -= .03
        me = bpy.data.meshes.new('star'); bm.to_mesh(me); bm.free(); me.materials.append(mat('startop', 0xffd25a, .3, .6, emit=0xffc040, es=3))
        st = bpy.data.objects.new('star', me); col.objects.link(st); st.location = (0, .015, top + .08); st.parent = root
        # white planter box with a red ribbon and snowy soil
        prim('primitive_cube_add', root, WOODW, size=1, location=(0, 0, .2)).scale = (.52, .52, .4)
        prim('primitive_cube_add', root, GOLD, size=1, location=(0, 0, .39)).scale = (.55, .55, .04)
        prim('primitive_cube_add', root, RED, size=1, location=(0, 0, .2)).scale = (.53, .1, .41)
        prim('primitive_cube_add', root, RED, size=1, location=(0, 0, .2)).scale = (.1, .53, .41)
        prim('primitive_uv_sphere_add', root, RED, radius=.07, location=(0, -.27, .32)).scale = (1.4, .5, .8)
        prim('primitive_uv_sphere_add', root, SNOW, radius=.25, location=(0, 0, .4)).scale = (1, 1, .25)
    else:
        prim('primitive_uv_sphere_add', root, SNOW, radius=R0 * .9, location=(0, 0, .02)).scale = (1, 1, .22)
    return root
tree('treeA', .42, 1.85, .62, False)
tree('treeB', .1, 2.2, .78, True)
for o in scn.objects:
    if o.type == 'CURVE':
        bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_vertex_color='ACTIVE')
print('SMALLTREE', len(scn.objects))
