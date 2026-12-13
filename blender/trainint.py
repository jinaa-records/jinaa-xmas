import bpy, bmesh, math, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
SAMPLES = int(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else 64
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
# camera at origin looking +Y. Wall plane at y=WY. Window hole centred, upper part of frame.
WY = 1.6; WW, WH, WZ = 1.5, 2.3, .6      # window width/height and centre height
def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def P(m): return m.node_tree.nodes['Principled BSDF']
def mat(name, col, rough=.5, metal=0., sheen=0., emit=None, es=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = P(m)
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if sheen: b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Tint'].default_value = (1, .6, .6, 1)
    if emit: b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = es
    return m
def wood(name, c1, c2, scale=6.):
    m = mat(name, c1, .45); nt = m.node_tree; b = P(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'Z'
    wv.inputs['Scale'].default_value = scale; wv.inputs['Distortion'].default_value = 7; wv.inputs['Detail'].default_value = 4
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40
    mr = nt.nodes.new('ShaderNodeMixRGB'); mr.inputs[1].default_value = (*lin(c1), 1); mr.inputs[2].default_value = (*lin(c2), 1)
    nt.links.new(tc.outputs['Object'], wv.inputs['Vector']); nt.links.new(wv.outputs['Fac'], mr.inputs['Fac']); nt.links.new(mr.outputs['Color'], b.inputs['Base Color'])
    bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = .15; nt.links.new(nz.outputs['Fac'], bm_.inputs['Height']); nt.links.new(bm_.outputs['Normal'], b.inputs['Normal'])
    return m
def velvet(name, col):
    m = mat(name, col, .8, sheen=1.0); nt = m.node_tree; b = P(m)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300
    bm_ = nt.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = .08; nt.links.new(nz.outputs['Fac'], bm_.inputs['Height']); nt.links.new(bm_.outputs['Normal'], b.inputs['Normal'])
    return m
MAHOG = wood('mahogany', 0x5a2412, 0x3a160a, 5.); OAK = wood('oak', 0x8a5228, 0x5e3417, 7.)
BRASS = mat('brass', 0xe8b850, .22, 1.); RED = velvet('redvelvet', 0xa0101e); GREEN = velvet('greenvelvet', 0x1f5e3e)
CREAM = mat('cream', 0xefe2c4, .6); PAPER = mat('paper', 0xf3e2b0, .7); CERAM = mat('ceramic', 0xf6f1e8, .15); CREDM = mat('mugred', 0xc8102e, .2)
COCOA = mat('cocoa', 0x4a2614, .2); WHITE = mat('marsh', 0xfdfbf6, .6); SHADE = mat('shade', 0xfff1d0, .3, emit=0xffd890, es=7)
GOLDROPE = mat('rope', 0xe0a840, .35, .6); HOLLY = mat('holly', 0x1f6a3a, .4); BERRY = mat('berry', 0xd1203a, .25)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def box(size, loc, m, bev=0., seg=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    if bev: md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = seg
    fin(o, m, bev > 0); apply(o); return o
def cyl(r, d, loc, m, v=32, rot=(0, 0, 0), r2=None):
    if r2 is None: bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    else: bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.object; fin(o, m); return o
def sph(r, loc, m, sc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=r, location=loc); o = bpy.context.object; o.scale = sc; fin(o, m); return o
def tube(pts, r, m, closed=False):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for q, c in zip(sp.bezier_points, pts): q.co = c; q.handle_left_type = q.handle_right_type = 'AUTO'
    sp.use_cyclic_u = closed; cu.bevel_depth = r; cu.bevel_resolution = 4; cu.use_fill_caps = True
    o = bpy.data.objects.new('t', cu); scn.collection.objects.link(o); sel(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; return fin(o, m)
def rrect(w, h, r, n=8):
    pts = []
    for cx, cz, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n); pts.append((cx + math.cos(a) * r, cz + math.sin(a) * r))
    return pts

# ---------- wall with a rounded window hole ----------
wall = box((6, .12, 7), (0, WY + .06, 0), MAHOG)
cut = box((WW, 1, WH), (0, WY, WZ), CREAM, bev=.28, seg=10)
md = wall.modifiers.new('hole', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; apply(wall); bpy.data.objects.remove(cut)
# raised panels around (wainscot below, framed panels at sides)
for sx in (-1, 1):
    for k, (zc, hh) in enumerate(((WZ + .55, 1.0), (WZ - .65, 1.0))):
        box((.55, .05, hh), (sx * (WW / 2 + .55), WY - .02, zc), MAHOG, bev=.03)
        box((.6, .03, hh + .06), (sx * (WW / 2 + .55), WY + .0, zc), OAK, bev=.01)
box((6, .06, .9), (0, WY - .02, -1.35), MAHOG, bev=.02)
for k in range(5): box((.7, .03, .6), (-2.0 + k * 1.0, WY - .06, -1.35), OAK, bev=.04)
box((6, .08, .07), (0, WY - .06, -.88), BRASS, bev=.02)
# brass window frame: rounded rectangle tube + inner cream reveal
pts = [(x, WY - .05, z + WZ) for x, z in rrect(WW + .06, WH + .06, .3)]
tube([Vector(p) for p in pts[::2]], .045, BRASS, closed=True)
pts2 = [(x, WY - .09, z + WZ) for x, z in rrect(WW + .26, WH + .26, .4)]
tube([Vector(p) for p in pts2[::2]], .03, OAK, closed=True)
# ---------- curtains (folded velvet), tie-backs, valance ----------
def curtain(side):
    bm = bmesh.new(); nx, nz = 26, 40; top, bot = WZ + WH / 2 + .35, WZ - WH / 2 - .45
    vs = []
    for j in range(nz + 1):
        t = j / nz; z = top - (top - bot) * t
        tie = math.exp(-((t - .58) / .12) ** 2)            # pinched at the tie-back
        width = .36 * (1 - .6 * tie) + .05 * (t > .58) * (t - .58)
        row = []
        for i in range(nx + 1):
            u = i / nx; x0 = side * (WW / 2 + .16) - side * width * (1 - u)
            x = x0 + side * .0; y = WY - .14 - .05 * math.sin(u * math.pi * 7) * (1 - .6 * tie) - .03 * tie
            row.append(bm.verts.new((x, y, z)))
        vs.append(row)
    for j in range(nz):
        for i in range(nx): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new('curtain'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('curtain', me); scn.collection.objects.link(o)
    md = o.modifiers.new('s', 'SOLIDIFY'); md.thickness = .015; fin(o, RED); apply(o)
    tz = top - (top - bot) * .58; tx = side * (WW / 2 + .02)
    bpy.ops.mesh.primitive_torus_add(major_radius=.16, minor_radius=.025, location=(tx, WY - .2, tz), rotation=(0, math.pi / 2, 0)); r = bpy.context.object; r.scale = (1, 1.4, .45); fin(r, GOLDROPE); apply(r)
    sph(.045, (tx - side * .04, WY - .26, tz - .1), GOLDROPE); cyl(.035, .16, (tx - side * .04, WY - .26, tz - .24), GOLDROPE, 16, r2=.012)
for s in (-1, 1): curtain(s)
# valance: scalloped velvet swags with a gold fringe line
vb = bmesh.new(); top = WZ + WH / 2 + .42; nseg = 4; nx = 120
rows = []
for j in range(9):
    t = j / 8; row = []
    for i in range(nx + 1):
        u = i / nx; x = -1.2 + 2.4 * u; sw = abs(math.sin(u * nseg * math.pi))
        z = top - t * (.2 + .22 * sw); y = WY - .2 - .06 * math.sin(t * math.pi) * sw
        row.append(vb.verts.new((x, y, z)))
    rows.append(row)
for j in range(8):
    for i in range(nx): vb.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
me = bpy.data.meshes.new('val'); vb.to_mesh(me); vb.free(); val = bpy.data.objects.new('val', me); scn.collection.objects.link(val); md = val.modifiers.new('s', 'SOLIDIFY'); md.thickness = .02; fin(val, RED); apply(val)
tube([Vector((-1.2 + 2.4 * i / 60, WY - .21, top - (.2 + .22 * abs(math.sin(i / 60 * nseg * math.pi))))) for i in range(61)], .018, GOLDROPE)
# holly sprig on the valance centre
for k in range(3): sph(.07, (-.08 + k * .08, WY - .25, top - .1), HOLLY, (1.5, .3, .6))
for k in range(3): sph(.03, (-.03 + k * .03, WY - .3, top - .14), BERRY)
# ---------- luggage rack (brass) ----------
for z, yo in ((2.3, .0), (2.18, -.12)): tube([Vector((-3, WY - .3 + yo, z)), Vector((3, WY - .3 + yo, z))], .028, BRASS)
for x in (-1.6, 0, 1.6): tube([Vector((x, WY - .02, 2.43)), Vector((x, WY - .28, 2.3)), Vector((x, WY - .42, 2.18))], .022, BRASS)
box((1.0, .4, .35), (-.55, WY - .3, 2.48), mat('case', 0x7a4a2a, .5), bev=.05); box((.6, .35, .28), (.5, WY - .3, 2.44), mat('case2', 0x2f4f6f, .5), bev=.05)
# ---------- wall sconces ----------
for s in (-1, 1):
    x = s * (WW / 2 + .33); z = WZ + .35
    cyl(.07, .04, (x, WY - .03, z), BRASS, 24, rot=(math.pi / 2, 0, 0))
    tube([Vector((x, WY - .05, z)), Vector((x, WY - .2, z + .05)), Vector((x, WY - .25, z + .15))], .015, BRASS)
    cyl(.1, .17, (x, WY - .25, z + .25), SHADE, 24, r2=.06)
    cyl(.105, .015, (x, WY - .25, z + .165), BRASS, 24)
    l = bpy.data.lights.new('sc', 'POINT'); l.energy = 25; l.color = (1, .82, .55); l.shadow_soft_size = .1; lo = bpy.data.objects.new('sc', l); scn.collection.objects.link(lo); lo.location = (x, WY - .32, z + .25)
# ---------- table under the window ----------
TZ = WZ - WH / 2 - .1
box((2.6, .65, .07), (0, WY - .34, TZ), OAK, bev=.02)
tube([Vector((-1.15, WY - .67, TZ + .03)), Vector((1.15, WY - .67, TZ + .03))], .02, BRASS)
box((.08, .5, .5), (0, WY - .3, TZ - .3), MAHOG, bev=.02, rot=(.5, 0, 0))
# hot chocolate mug with marshmallows + saucer, ticket, little holly vase
mx, my = -.45, WY - .42
cyl(.13, .015, (mx, my, TZ + .045), CERAM, 40)
cyl(.075, .17, (mx, my, TZ + .14), CREDM, 40, r2=.085)
cyl(.07, .01, (mx, my, TZ + .22), COCOA, 40)
bpy.ops.mesh.primitive_torus_add(major_radius=.055, minor_radius=.014, location=(mx + .1, my, TZ + .14), rotation=(math.pi / 2, 0, 0)); h = bpy.context.object; h.scale = (1, 1, 1.25); fin(h, CREDM); apply(h)
for k, (dx, dy) in enumerate(((-.025, .01), (.025, -.01), (0, .03), (.03, .025))): box((.03, .03, .03), (mx + dx, my + dy, TZ + .232), WHITE, bev=.008, rot=(0, 0, k))
box((.42, .17, .004), (.42, WY - .45, TZ + .04), PAPER, rot=(0, 0, -.25)); box((.42, .17, .004), (.45, WY - .45, TZ + .039), mat('ink', 0x8a2010, .6), rot=(0, 0, -.25)) if False else None
for k in range(6): box((.015, .1, .002), (.29 + k * .055, WY - .45 + k * .014, TZ + .043), mat('stripe%d' % k, 0xb0303a, .6), rot=(0, 0, -.25))
cyl(.045, .16, (.1, WY - .2, TZ + .115), mat('vase', 0xdfe8f0, .05), 24)
for k in range(5): sph(.05, (.1 + math.cos(k * 1.3) * .05, WY - .2, TZ + .24 + (k % 2) * .04), HOLLY, (1.4, .4, .6))
for k in range(3): sph(.02, (.08 + k * .02, WY - .24, TZ + .25), BERRY)
# ---------- tufted green velvet seat backs in the foreground ----------
def seat(x0):
    b = box((1.4, .35, 1.0), (x0, .55, -1.3), GREEN, bev=.12, seg=6)
    md = b.modifiers.new('sub', 'SUBSURF'); md.levels = 1; apply(b)
    for i in range(4):
        for j in range(2):
            sph(.025, (x0 - .5 + i * .33 + (j % 2) * .16, .37, -1.05 - j * .25), mat('btn', 0x103a24, .5))
    tube([Vector((x0 - .69, .43, -.8)), Vector((x0 + .69, .43, -.8))], .03, BRASS)
for x0 in (-.85, .85): seat(x0)
# ---------- light + camera ----------
l = bpy.data.lights.new('fill', 'AREA'); l.energy = 120; l.size = 3; l.color = (1, .9, .8); lo = bpy.data.objects.new('fill', l); scn.collection.objects.link(lo); lo.location = (0, -.6, 2.2); lo.rotation_euler = (math.radians(30), 0, 0)
l2 = bpy.data.lights.new('win', 'AREA'); l2.energy = 60; l2.size = 2; l2.color = (.7, .8, 1.); lo2 = bpy.data.objects.new('win', l2); scn.collection.objects.link(lo2); lo2.location = (0, WY + .6, WZ); lo2.rotation_euler = (math.radians(-90), 0, 0)
cd = bpy.data.cameras.new('c'); cd.lens = 22; cam = bpy.data.objects.new('c', cd); scn.collection.objects.link(cam); scn.camera = cam
cam.location = (0, -1.25, .55); cam.rotation_euler = (math.radians(90), 0, 0)
cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = .3
scn.render.engine = 'CYCLES'; scn.cycles.samples = SAMPLES; scn.cycles.use_denoising = True
scn.render.film_transparent = True; scn.render.resolution_x = 900; scn.render.resolution_y = 1950
scn.render.resolution_percentage = 35 if SAMPLES < 16 else 100; scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_mode = 'RGBA'
scn.view_settings.view_transform = 'Standard'
scn.render.filepath = OUT; bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath='/home/claude/xmas/blender/trainint.blend')
print('DONE')
