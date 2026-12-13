import bpy, bmesh, math, sys, random
from mathutils import Vector, noise
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def material(name, col_img, nrm_img, rough, nstr):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    c = nt.nodes.new('ShaderNodeTexImage'); c.image = bpy.data.images.load(col_img); nt.links.new(c.outputs['Color'], b.inputs['Base Color'])
    n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(nrm_img); n.image.colorspace_settings.name = 'Non-Color'
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
    nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    try:
        b.inputs['Sheen Weight'].default_value = .25 if name == 'velvet' else .3
        b.inputs['Sheen Tint'].default_value = (1, .35, .35, 1) if name == 'velvet' else (1, 1, 1, 1)
    except Exception: pass
    return m
VEL = material('velvet', '/tmp/hat/velvet_c.png', '/tmp/hat/velvet_n.png', .72, .8)
FUR = material('fur', '/tmp/hat/fur_c.png', '/tmp/hat/fur_n.png', .95, 1.3)

def obj(name, bm, m):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return o

# ---------- body: a soft velvet cone swept along a drooping path ----------
# front = -Y, back = +Y (glTF +Z is front). The tip flops back and a little to the wearer's left.
def bez(t, P):
    n = len(P) - 1; r = Vector((0, 0, 0))
    for i, p in enumerate(P): r += Vector(p) * math.comb(n, i) * (1 - t) ** (n - i) * t ** i
    return r
PATH = [(0, 0, .012), (0, -.005, .13), (.0, .03, .23), (.03, .13, .25), (.05, .19, .17)]
NR, NS = 48, 44
bm = bmesh.new(); uv = bm.loops.layers.uv.new(); rings = []
prev_n = Vector((1, 0, 0)); pts = [bez(i / (NR - 1), PATH) for i in range(NR)]
for i, p in enumerate(pts):
    t = i / (NR - 1)
    tan = (pts[min(i + 1, NR - 1)] - pts[max(i - 1, 0)]).normalized()
    side = (prev_n - tan * prev_n.dot(tan)).normalized(); prev_n = side; up = tan.cross(side)
    R = .112 * (1 - t) ** .85 + .006
    R *= 1 + .06 * math.sin(t * math.pi) * (t < .5)      # slight belly just above the brim
    ring = []
    for j in range(NS):
        a = j / NS * 2 * math.pi
        # soft cloth folds: a few long vertical creases + crumples where it bends over
        fold = .045 * math.sin(a * 5 + t * 2.5) * (1 - t) * .8 + .03 * math.sin(a * 9 - t * 7) * math.sin(t * math.pi)
        bend = math.exp(-((t - .55) / .13) ** 2)
        crumple = .09 * bend * max(0, math.cos(a - 1.3)) * (.6 + .4 * math.sin(a * 13 + t * 20))
        nn = noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, t * 6))) * .05
        r = R * (1 + fold + nn - crumple)
        if t < .5: r *= 1 - .07 * bend * math.sin(a) ** 2        # flattened a touch front-to-back
        v = p + side * math.cos(a) * r + up * math.sin(a) * r
        ring.append(bm.verts.new(v))
    rings.append(ring)
for i in range(NR - 1):
    for j in range(NS):
        j2 = (j + 1) % NS
        f = bm.faces.new((rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]))
        for l, (u, v) in zip(f.loops, ((j, i), (j + 1, i), (j + 1, i + 1), (j, i + 1))):
            l[uv].uv = (u / NS * 3, v / (NR - 1) * 4)
bm.faces.new(list(reversed(rings[0])))
tip = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * .004)
for j in range(NS): bm.faces.new((rings[-1][j], rings[-1][(j + 1) % NS], tip))
body = obj('hat_body', bm, VEL)

# ---------- fur brim: thick fluffy band with clumps ----------
def fluffy(name, bm, amp, freq, m):
    bm.normal_update()
    for v in bm.verts:
        n = v.normal
        d = noise.noise(v.co * freq) * .55 + noise.noise(v.co * freq * 2.7) * .3 + noise.noise(v.co * freq * 6) * .15
        d = max(-.4, d) + .25
        v.co += n * amp * d
    return obj(name, bm, m)
bm = bmesh.new(); uv = bm.loops.layers.uv.new()
NU, NV = 112, 24; R0 = .108; rr, rz = .03, .038
grid = []
for i in range(NU):
    a = i / NU * 2 * math.pi; row = []
    for j in range(NV):
        b = j / NV * 2 * math.pi
        rad = R0 + rr * math.cos(b) * (1 + .12 * math.sin(a * 7)); z = rz * math.sin(b) + .01
        row.append(bm.verts.new((math.cos(a) * rad, math.sin(a) * rad * .97, z)))
    grid.append(row)
for i in range(NU):
    for j in range(NV):
        i2, j2 = (i + 1) % NU, (j + 1) % NV
        f = bm.faces.new((grid[i][j], grid[i2][j], grid[i2][j2], grid[i][j2]))
        for l, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
            l[uv].uv = (u / NU * 8, v / NV * 1.6)
brim = fluffy('hat_brim', bm, .012, 34, FUR)

# ---------- pompom ----------
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4, radius=.036)
uv = bm.loops.layers.uv.new()
for f in bm.faces:
    for l in f.loops:
        c = l.vert.co.normalized(); l[uv].uv = (math.atan2(c.y, c.x) / math.pi + 1, math.acos(max(-1, min(1, c.z))) / math.pi * 1.5)
pc = pts[-1] + Vector((.004, .006, -.02))
for v in bm.verts: v.co += pc
pom = fluffy('hat_pom', bm, .009, 70, FUR)

bpy.ops.object.select_all(action='DESELECT')
for o in (body, brim, pom):
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply_all = None
root = bpy.data.objects.new('SantaHat', None); scn.collection.objects.link(root)
for o in (body, brim, pom): o.parent = root
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='JPEG', export_image_quality=88)
print('DONE', [len(o.data.polygons) for o in (body, brim, pom)])
