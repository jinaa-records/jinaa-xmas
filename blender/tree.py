import bpy, bmesh, math, random, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
col = scn.collection

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def mat(name, hexcol, rough=.6, metal=0., emit=None, vcol=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(hexcol), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = 2.5
    if vcol:
        a = nt.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    m.use_backface_culling = False
    return m
NEEDLE = mat('needle', 0xffffff, .8, vcol=True)
CORE = mat('core', 0x0c2618, .95)
BARK = mat('bark', 0x4a3020, .9)
GOLD = mat('gold', 0xe8b54a, .25, .9)
PEARL = mat('pearl', 0xfff4ea, .2, .2)
STAR = mat('star', 0xffd25a, .25, .8, emit=0xffc040)
VELVET = mat('velvet', 0xb3263a, .8)
FUR = mat('fur', 0xfbf7f2, .95)
ORN = {k: mat('orn_' + k, v, .18, m) for k, v, m in [('red', 0xd1263f, .3), ('gold', 0xe8b54a, .9), ('pink', 0xff9fbf, .3), ('mint', 0x8fe6cf, .3), ('silver', 0xe8eaf2, .9), ('white', 0xfff8f0, .2)]}

def R(h):  # crown radius at height h
    return max(0.0, 5.6 * (1 - (h - .8) / 12.6) ** 1.05)

# ---------- one spruce branch (pointing +X, length 1) ----------
def branch_mesh():
    bm = bmesh.new(); cl = bm.loops.layers.color.new('Col')
    def tri(a, b, c, ca, cb, cc):
        f = bm.faces.new((bm.verts.new(a), bm.verts.new(b), bm.verts.new(c)))
        for lp, cc_ in zip(f.loops, (ca, cb, cc)): lp[cl] = (*cc_, 1)
    dark, mid, tip, twig = lin(0x1c4a32), lin(0x2f7048), lin(0x74b06a), lin(0x3d2a1c)
    # spine
    tri((0, .02, 0), (0, -.02, 0), (1, 0, 0), twig, twig, mid)
    for layer, (zo, ang0, n) in enumerate(((0, 52, 15), (.035, 40, 12), (-.03, 64, 10))):
        for i in range(n):
            t = (i + .7) / (n + .4); L = .32 * (1 - t) ** .7 + .07
            for s in (1, -1):
                a = math.radians(ang0 + random.uniform(-8, 8)) * s
                base = Vector((t, 0, zo)); d = Vector((math.cos(a), math.sin(a), 0)); nrm = Vector((-d.y, d.x, 0))
                tipp = base + d * L + Vector((0, 0, random.uniform(-.02, .03)))
                w = .045 if layer == 0 else .035
                tri(base + nrm * w / 2, base - nrm * w / 2, tipp, dark, dark, tip if t > .5 or layer else mid)
                # small needle tuft at the twig tip
                for k in (-1, 1):
                    e = tipp - d * L * .35; d2 = (d + nrm * .6 * k).normalized()
                    tri(e + nrm * .01, e - nrm * .01, e + d2 * L * .3, mid, mid, tip)
    for v in bm.verts:
        x = v.co.x; v.co.z -= .3 * x * x + .05 * abs(v.co.y)  # droop
    me = bpy.data.meshes.new('branch'); bm.to_mesh(me); bm.free()
    me.materials.append(NEEDLE); return me
BR = branch_mesh()

def link(name, me, loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    o = bpy.data.objects.new(name, me); col.objects.link(o); o.location = loc; o.rotation_euler = rot; o.scale = sc; return o

# trunk + dark inner core so the crown never looks hollow
bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=.38, radius2=.08, depth=13, location=(0, 0, 6.5)); t = bpy.context.object; t.name = 'trunk'; t.data.materials.append(BARK)
bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=2.7, radius2=.15, depth=11.8, location=(0, 0, 6.7)); c = bpy.context.object; c.name = 'core'; c.data.materials.append(CORE)

# ---------- branch whorls ----------
GA = math.radians(137.5); k = 0; h = .9
while h < 13.2:
    r = R(h); n = max(5, int(2 * math.pi * max(r, .4) / .6))
    for i in range(n):
        a = i / n * 2 * math.pi + k * GA + random.uniform(-.12, .12)
        L = max(.45, r * random.uniform(.95, 1.12))
        pitch = math.radians(random.uniform(4, 14) + 10 * (1 - h / 13)) - (math.radians(18) if h > 11.5 else 0)
        link('b', BR, (0, 0, h + random.uniform(-.06, .06)), (random.uniform(-.25, .25), pitch, a), (L, L * random.uniform(.8, 1.0), L * .85))
    # leader tip
    k += 1; h += .25 if h < 11 else .2
for i in range(5):
    a = i / 5 * 6.283
    link('b', BR, (0, 0, 13.1), (0, math.radians(-60), a), (.55, .5, .5))

# ---------- ornaments ----------
bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1); ball = bpy.context.object; balls = {}
for kname, m in ORN.items():
    me = ball.data.copy(); me.materials.clear(); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    balls[kname] = me
bpy.data.objects.remove(ball)
bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1, depth=1); cap = bpy.context.object; capme = cap.data; capme.materials.append(GOLD); bpy.data.objects.remove(cap)
keys = list(ORN.keys())
for i in range(170):
    hh = random.uniform(1.2, 12.4); a = random.uniform(0, 6.283); rr = R(hh) * random.uniform(.82, .96) - .1
    s = random.uniform(.14, .22) * (1 - hh / 22)
    p = Vector((math.cos(a) * rr, math.sin(a) * rr, hh - .3 * (rr / max(R(hh), .1)) ** 2 * R(hh) * .25))
    kname = keys[i % len(keys)]
    link('o', balls[kname], p, (0, 0, 0), (s, s, s))
    link('c', capme, p + Vector((0, 0, s * 1.02)), (0, 0, 0), (s * .3, s * .3, s * .25))

# ---------- bead garlands (spiral) ----------
def spiral(name, m, turns, off, rad, h0=1.3, h1=12.2):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = rad; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); N = 220; sp.points.add(N - 1)
    for j in range(N):
        u = j / (N - 1); hh = h0 + (h1 - h0) * u; a = u * turns * 6.283 + off; rr = R(hh) * .86
        sag = .18 * abs(math.sin(u * turns * 6.283 * 3))  # swags between branches
        sp.points[j].co = (math.cos(a) * rr, math.sin(a) * rr, hh - sag, 1)
    o = bpy.data.objects.new(name, cu); col.objects.link(o); o.data.materials.append(m)
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.convert(target='MESH'); o.select_set(False)
spiral('garland_gold', GOLD, 4.2, 0, .045)
spiral('garland_pearl', PEARL, 4.2, 3.1, .035)

# ---------- star topper ----------
me = bpy.data.meshes.new('star'); bm = bmesh.new(); vs = []
for i in range(10):
    r = .62 if i % 2 == 0 else .26; a = math.pi / 2 + i * math.pi / 5
    vs.append(bm.verts.new((math.cos(a) * r, 0, math.sin(a) * r)))
f = bm.faces.new(vs); ext = bmesh.ops.extrude_face_region(bm, geom=[f])
for v in [e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)]: v.co.y -= .14
bmesh.ops.translate(bm, verts=bm.verts, vec=(0, .07, 0))
cen = bm.verts.new((0, -.22, 0)); cen2 = bm.verts.new((0, .22, 0))
bm.to_mesh(me); bm.free()
star = bpy.data.objects.new('star', me); col.objects.link(star); star.location = (0, 0, 13.75); star.data.materials.append(STAR)
md = star.modifiers.new('b', 'BEVEL'); md.width = .04; md.segments = 2

# ---------- skirt & gifts ----------
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.4, depth=.05, location=(0, 0, .025)); sk = bpy.context.object; sk.name = 'skirt'; sk.data.materials.append(VELVET)
bpy.ops.mesh.primitive_torus_add(major_radius=2.4, minor_radius=.12, major_segments=48, minor_segments=10, location=(0, 0, .08)); fu = bpy.context.object; fu.name = 'skirtfur'; fu.data.materials.append(FUR)
for p in fu.data.polygons: p.use_smooth = True
GIFT = [(0xff9fbf, 0xffffff), (0x8fe6cf, 0xd1263f), (0xd1263f, 0xffd25a), (0xfff4ea, 0xd1263f), (0xe8b54a, 0xffffff), (0xb49bff, 0xffffff)]
for i, (gc, rc) in enumerate(GIFT):
    a = i / len(GIFT) * 6.283 + .4; d = random.uniform(1.4, 2.0); s = random.uniform(.45, .8)
    loc = (math.cos(a) * d, math.sin(a) * d, s / 2 + .05)
    bpy.ops.mesh.primitive_cube_add(size=s, location=loc, rotation=(0, 0, a)); b = bpy.context.object; b.name = 'gift'; b.data.materials.append(mat('g%d' % i, gc, .5))
    m = b.modifiers.new('b', 'BEVEL'); m.width = .02; m.segments = 2
    rm = mat('r%d' % i, rc, .35, .2)
    for sx, sy in ((1.02, .14), (.14, 1.02)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=(0, 0, a)); r = bpy.context.object; r.name = 'ribbon'; r.scale = (s * sx, s * sy, s * 1.02); r.data.materials.append(rm)
    bpy.ops.mesh.primitive_torus_add(major_radius=s * .14, minor_radius=s * .04, location=(loc[0], loc[1], s + .08), rotation=(math.pi / 2, 0, a)); bw = bpy.context.object; bw.name = 'bow'; bw.data.materials.append(rm)

bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True, export_gpu_instances=True, export_vertex_color='ACTIVE')
print('TREE objects', len(scn.objects))
