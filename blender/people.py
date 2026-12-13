import bpy, bmesh, math, sys, random
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ---------- palette: every part samples one texel of a 16x1 palette, so a person is ONE draw call ----------
SLOTS = ['skin', 'hair', 'coat', 'trim', 'pants', 'shoe', 'scarf', 'hat', 'dark', 'bag', 'lip', 'white', 'sole', 'fur', 'brow', 'cheek']
SL = {n: i for i, n in enumerate(SLOTS)}
DEF = [0xe7bea8, 0x2a1d18, 0x7c5cbf, 0x5a4290, 0x3b3550, 0x2c2633, 0xd1263f, 0xffffff, 0x150d0b, 0x8a5a3a, 0xc76b78, 0xfaf7f2, 0xe8e2da, 0xefe6d8, 0x2a1d18, 0xe9a9a0]
img = bpy.data.images.new('palette', 16, 1)
px = []
for h in DEF:
    px += [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255, 1]
img.pixels = px; img.filepath_raw = '/tmp/palette.png'; img.file_format = 'PNG'; img.save()
M = bpy.data.materials.new('person'); M.use_nodes = True
bs = M.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = .82
tx = M.node_tree.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.interpolation = 'Closest'
M.node_tree.links.new(tx.outputs['Color'], bs.inputs['Base Color'])

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)

PARTS = []
def fin(o, slot, wk, smooth=True):
    o.data.materials.clear(); o.data.materials.append(M)
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    me = o.data
    if not me.uv_layers: me.uv_layers.new()
    u = (SL[slot] + .5) / 16
    for l in me.uv_layers[0].data: l.uv = (u, .5)
    o['wk'] = wk; PARTS.append(o); return o
def from_bm(name, bm, slot, wk, smooth=True):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); scn.collection.objects.link(o); return fin(o, slot, wk, smooth)
def sphere(name, r, loc, sc=(1, 1, 1), slot='skin', wk='head', seg=16, ring=10, rot=(0, 0, 0), cut=None, face=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=ring, radius=r, location=(0, 0, 0))
    o = bpy.context.object; o.name = name
    if cut is not None:   # keep only the top part (z > cut*r) -> caps, hats
        bm = bmesh.new(); bm.from_mesh(o.data)
        dead = [v for v in bm.verts if v.co.z < (cut if not face or v.co.y < .02 * r else min(cut, -.62 + .3 * max(0, -v.co.y / r) )) * r - 1e-4 - (0 if not face else max(0, v.co.y) * .9) or (face and v.co.y < -.25 * r and v.co.z < .42 * r and abs(v.co.x) < .82 * r)]
        bmesh.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(o.data); bm.free()
    o.scale = sc; o.rotation_euler = rot; o.location = loc
    fin(o, slot, wk); apply(o); return o
def cyl(name, a, b, r1, r2, slot, wk, seg=12, sy=1.):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r1, radius2=r2, depth=d.length, location=(0, 0, 0))
    o = bpy.context.object; o.name = name; o.scale = (1, sy, 1); apply(o)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized()); o.location = (a + b) / 2
    fin(o, slot, wk); apply(o); return o
def lathe(name, prof, slot, wk, seg=24, sy=1., cx=0., cy=0., rf=None, cap=False, capb=False):
    """prof: [(radius, z)], rf(angle, z) -> radius multiplier (folds, puffer ridges)"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = []
        for i in range(seg):
            a = i / seg * 6.2832; k = rf(a, z) if rf else 1.
            ring.append(bm.verts.new((cx + math.cos(a) * r * k, cy + math.sin(a) * r * sy * k, z)))
        rings.append(ring)
    for A, B in zip(rings, rings[1:]):
        for i in range(seg): bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
    if cap: bm.faces.new(rings[-1])
    if capb: bm.faces.new(list(reversed(rings[0])))
    o = from_bm(name, bm, slot, wk)
    sel(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    return o
def box(name, loc, size, slot, wk, rot=(0, 0, 0), bev=0.):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0)); o = bpy.context.object; o.name = name; o.scale = size
    apply(o)
    if bev:
        md = o.modifiers.new('b', 'BEVEL'); md.width = bev; md.segments = 2
    o.rotation_euler = rot; o.location = loc; fin(o, slot, wk, smooth=bev > 0); apply(o); return o
def tube(name, pts, r, slot, wk, res=8):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    cu.bevel_depth = r; cu.bevel_resolution = 2; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); scn.collection.objects.link(o); sel(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object
    return fin(o, slot, wk)

# ---------- skeleton (shared by every variant), front = -Y, z up ----------
SH = 1.335   # shoulder height
J = dict(hips=.95, knee=.47, ank=.075, hipx=.085, shx=.175, elb=(.205, 1.075), wr=(.215, .84), neck=1.42)

# ---------- body builders ----------
def head(fem, hair, hat):
    hz = 1.555
    sphere('head', .108, (0, 0, hz), (.9, .98, 1.08), 'skin', 'head', 20, 14)
    sphere('jaw', .085, (0, -.012, hz - .05), (.88, .9, .78), 'skin', 'head', 16, 10)
    sphere('nose', .018, (0, -.104, hz - .012), (.7, .9, 1.25), 'skin', 'head', 10, 6)
    for s in (-1, 1):
        sphere('ear', .022, (s * .098, .0, hz), (.45, .8, 1.15), 'skin', 'head', 8, 6)
        sphere('eyew', .015, (s * .036, -.089, hz + .012), (1.3, .45, .85), 'white', 'head', 10, 6)
        sphere('eye', .0105, (s * .035, -.094, hz + .012), (1, .45, 1), 'dark', 'head', 10, 6)
        box('brow', (s * .038, -.097, hz + .042), (.034, .008, .007 if fem else .01), 'brow', 'head', (0, s * (-.12 if fem else -.05), 0))
        if fem: sphere('cheek', .02, (s * .055, -.083, hz - .028), (1.2, .4, .8), 'cheek', 'head', 8, 6)
    sphere('lip', .02, (0, -.094, hz - .055), (1.3, .45, .45), 'lip', 'head', 10, 6)
    cyl('neck', (0, .005, 1.38), (0, .005, 1.47), .044, .04, 'skin', 'neck')
    # hair
    if hair == 'short':
        sphere('hairc', .114, (0, .006, hz + .012), (.94, 1.0, 1.06), 'hair', 'head', 20, 12, cut=-.05, face=True)
        sphere('fringe', .06, (0, -.06, hz + .07), (1.5, .7, .55), 'hair', 'head', 12, 8)
    elif hair == 'long':
        sphere('hairc', .116, (0, .006, hz + .01), (.95, 1.02, 1.07), 'hair', 'head', 20, 12, cut=-.2, face=True)
        lathe('hairback', [(.1, hz + .02), (.11, hz - .06), (.105, hz - .17), (.095, 1.31), (.07, 1.27)], 'hair', 'head', seg=20, cy=.025, sy=.75,
              rf=lambda a, z: (1. if math.sin(a) > -.35 else .2))
        sphere('fringe', .062, (0, -.066, hz + .062), (1.55, .65, .5), 'hair', 'head', 12, 8)
    elif hair == 'bob':
        sphere('hairc', .118, (0, .004, hz + .006), (.98, 1.03, 1.06), 'hair', 'head', 20, 12, cut=-.55, face=True)
        sphere('fringe', .065, (0, -.07, hz + .055), (1.55, .6, .55), 'hair', 'head', 12, 8)
    elif hair == 'pony':
        sphere('hairc', .114, (0, .006, hz + .012), (.94, 1.0, 1.06), 'hair', 'head', 20, 12, cut=-.1, face=True)
        sphere('bun', .035, (0, .1, hz + .05), (1, 1, 1), 'hair', 'head', 10, 8)
        tube('tail', [(0, .115, hz + .04), (0, .135, hz - .05), (0, .12, hz - .15)], .028, 'hair', 'head')
        sphere('fringe', .06, (0, -.064, hz + .066), (1.5, .6, .5), 'hair', 'head', 12, 8)
    # headwear
    if hat == 'beanie':
        sphere('beanie', .122, (0, .004, hz + .03), (.97, 1.02, 1.05), 'hat', 'head', 20, 12, cut=.05)
        lathe('beaniecuff', [(.118, hz + .035), (.12, hz + .07)], 'hat', 'head', seg=20, sy=1.04,
              rf=lambda a, z: 1. + .015 * math.cos(a * 18))
        sphere('pom', .038, (0, .004, hz + .158), (1, 1, 1), 'white', 'head', 10, 8)
    elif hat == 'muff':
        tube('muffband', [(-.112, 0, hz + .0), (-.09, 0, hz + .1), (0, 0, hz + .135), (.09, 0, hz + .1), (.112, 0, hz)], .009, 'trim', 'head')
        for s in (-1, 1): sphere('muff', .04, (s * .112, .0, hz - .005), (.55, 1, 1), 'fur', 'head', 12, 8)
    elif hat == 'cap':   # knitted beret
        sphere('beret', .13, (0, .01, hz + .06), (1.05, 1.05, .45), 'hat', 'head', 20, 10)

def torso(kind, fem, scarf, hood=False):
    w = .92 if fem else 1.08
    def folds(a, z, amp=.012, n=7):
        return 1 + amp * math.sin(a * n + z * 3)
    if kind == 'puffer':
        def rf(a, z): return 1 + .06 * abs(math.sin((z - .9) / .095 * math.pi))
        prof = [(.2, .86), (.205, .9), (.2, .98), (.19, 1.08), (.2, 1.18), (.205, 1.28), (.19, 1.36), (.13, 1.41), (.06, 1.43)]
        lathe('coat', [(r * w, z) for r, z in prof], 'coat', 'torso', seg=24, sy=.74, rf=rf)
        lathe('hem', [(.205 * w, .845), (.21 * w, .875)], 'trim', 'torso', seg=24, sy=.74)
        box('zip', (0, -.153 * (1 if fem else 1.04), 1.13), (.012, .01, .52), 'trim', 'torso')
    elif kind in ('long', 'over', 'parka'):
        flare = .3 if kind == 'long' else .27
        bot = .5 if kind == 'long' else (.55 if kind == 'over' else .66)
        prof = [(flare, bot), (flare * .93, bot + .12), ((flare * .86), .8), (.2, .93), (.185, 1.03), (.19, 1.16), (.2, 1.28), (.185, 1.36), (.12, 1.415), (.06, 1.43)]
        lathe('coat', [(r * w, z) for r, z in prof], 'coat', 'torso', seg=28, sy=.72, rf=lambda a, z: folds(a, z, .02 if z < .9 else .006, 9), capb=False)
        # front opening line + buttons / toggles
        box('placket', (.0, -.142 * w, (bot + 1.33) / 2 + .02), (.016, .01, (1.33 - bot) * .9), 'trim', 'torso')
        for i in range(4 if kind != 'parka' else 5):
            z = 1.25 - i * .12
            if z < bot + .05: break
            r = .2 * w * (1 + max(0, .9 - z) * .5)
            sphere('btn', .011, (.04 if kind == 'over' else 0, -r * .72 - .006, z), (1, .5, 1), 'trim' if kind != 'over' else 'dark', 'torso', 8, 6)
        if kind in ('long', 'over'):
            lathe('belt', [(.188 * w * 1.035, .94), (.186 * w * 1.035, .985)], 'trim', 'torso', seg=28, sy=.74)
            for s in (-1, 1): box('lapel', (s * .055, -.128 * w, 1.31), (.05, .012, .13), 'coat', 'torso', (0, s * .45, 0))
            for s in (-1, 1): box('pocket', (s * .12 * w, -.205, .84), (.075, .01, .014), 'trim', 'torso', (0, 0, s * .5))
        if kind == 'parka':
            for s in (-1, 1): box('pocket', (s * .11 * w, -.158, .86), (.09, .02, .1), 'coat', 'torso', bev=.006)
    else:   # sweater/jacket short
        prof = [(.19, .88), (.19, .98), (.183, 1.08), (.19, 1.2), (.198, 1.3), (.18, 1.37), (.12, 1.41), (.06, 1.43)]
        lathe('coat', [(r * w, z) for r, z in prof], 'coat', 'torso', seg=24, sy=.72, rf=lambda a, z: folds(a, z, .01, 11))
        lathe('hem', [(.193 * w, .87), (.195 * w, .9)], 'trim', 'torso', seg=24, sy=.72, rf=lambda a, z: 1 + .02 * math.cos(a * 30))
    # hips under a short coat
    if kind in ('puffer', 'short'):
        lathe('pelvis', [(.17 * w, .8), (.18 * w, .87), (.17 * w, .9)], 'pants', 'hips', seg=20, sy=.78)
    # collar / hood
    if hood:
        lathe('hood', [(.13, 1.38), (.155, 1.42), (.14, 1.47), (.08, 1.5)], 'coat', 'torso', seg=20, cy=.05, sy=.9, rf=lambda a, z: 1. if math.sin(a) > -.2 else .55)
        lathe('furrim', [(.13, 1.47), (.15, 1.49), (.13, 1.515)], 'fur', 'torso', seg=20, cy=.05, sy=.9, rf=lambda a, z: 1. if math.sin(a) > -.2 else .55)
    elif kind != 'puffer':
        lathe('collar', [(.105, 1.39), (.1, 1.45)], 'trim' if kind == 'short' else 'coat', 'torso', seg=20, sy=.9)
    else:
        lathe('collar', [(.1, 1.39), (.098, 1.47)], 'coat', 'torso', seg=20, sy=.92, rf=lambda a, z: 1 + .05 * abs(math.sin((z - 1.39) / .08 * math.pi)))
    if scarf:
        lathe('scarf', [(.098, 1.385), (.108, 1.41), (.102, 1.46)], 'scarf', 'neck', seg=20, sy=.95, rf=lambda a, z: 1 + .04 * math.sin(a * 5 + z * 40))
        box('scarftail', (.055, -.125 * w, 1.26), (.075, .022, .25), 'scarf', 'torso', (.08, 0, -.05), bev=.008)
        for i in range(5): box('fringe', (.03 + i * .013, -.128 * w, 1.125), (.005, .006, .035), 'scarf', 'torso')

def arms(kind, fem, hands, sleeve='coat'):
    w = .92 if fem else 1.08
    puff = kind == 'puffer'
    for s in (-1, 1):
        sh = Vector((s * J['shx'] * w, 0, SH)); el = Vector((s * J['elb'][0] * w, .01, J['elb'][1])); wr = Vector((s * J['wr'][0] * w, -.01, J['wr'][1]))
        sphere('shoulder', .058, sh + Vector((-s * .008, 0, -.008)), (1, .95, .9), sleeve, 'arm', 14, 10)
        r0, r1, r2 = (.064, .056, .05) if puff else (.056, .048, .042)
        # sleeve as one bent tube (smooth elbow when skinned)
        pts = [sh + (el - sh) * t for t in (0, .33, .66, 1.)] + [el + (wr - el) * t for t in (.33, .66, 1.)]
        bm = bmesh.new(); rings = []; seg = 12
        for i, p in enumerate(pts):
            t = i / (len(pts) - 1); r = r0 + (r2 - r0) * t
            if puff: r *= 1 + .07 * abs(math.sin(t * math.pi * 4))
            d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            q = Vector((0, 0, 1)).rotation_difference(d)
            rings.append([bm.verts.new(p + q @ Vector((math.cos(a / seg * 6.2832) * r, math.sin(a / seg * 6.2832) * r, 0))) for a in range(seg)])
        for A, B in zip(rings, rings[1:]):
            for i in range(seg): bm.faces.new((A[i], A[(i + 1) % seg], B[(i + 1) % seg], B[i]))
        o = from_bm('sleeve', bm, sleeve, 'arm')
        sel(o); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
        cyl('cuff', wr + Vector((0, 0, .03)), wr - Vector((0, 0, .005)), r2 + .006, r2 + .006, 'trim', 'arm', 12)
        hc = wr + Vector((0, -.004, -.065))
        if hands == 'mitten':
            sphere('mitten', .036, hc, (.65, .95, 1.25), 'scarf', 'arm', 12, 8)
            sphere('mthumb', .014, hc + Vector((-s * .01, -.028, .012)), (1, 1, 1.4), 'scarf', 'arm', 8, 6)
        else:
            sphere('hand', .032, hc, (.55, .95, 1.25), 'skin', 'arm', 12, 8)
            sphere('fing', .022, hc + Vector((0, -.004, -.045)), (.5, .9, 1.3), 'skin', 'arm', 10, 6)
            cyl('thumb', hc + Vector((-.012 * s, -.02, .01)), hc + Vector((-.016 * s, -.034, -.02)), .009, .007, 'skin', 'arm', 8)

def legs(pants, shoe, fem, longcoat):
    for s in (-1, 1):
        x = J['hipx'] * s * (.95 if fem else 1)
        if pants == 'tights':
            prof = [(.064, .9), (.06, .78), (.052, .6), (.044, .49), (.043, .44), (.046, .34), (.036, .2), (.03, .12), (.029, .09)]
            sl = 'pants'
        elif pants == 'jeans':
            prof = [(.07, .9), (.068, .78), (.058, .6), (.051, .48), (.05, .4), (.049, .25), (.048, .1), (.05, .07)]
            sl = 'pants'
        else:   # slim trousers
            prof = [(.068, .9), (.064, .78), (.055, .6), (.048, .48), (.046, .4), (.044, .25), (.042, .1), (.044, .075)]
            sl = 'pants'
        lathe('leg', [(r, z) for r, z in prof], sl, 'leg', seg=14, cx=x, sy=.92)
        if pants == 'jeans':
            lathe('cuffj', [(.051, .07), (.051, .1)], 'trim', 'leg', seg=14, cx=x, sy=.92)
        if shoe == 'boot':
            lathe('bootshaft', [(.037, .045), (.038, .12), (.042, .24), (.044, .26)], 'shoe', 'leg', seg=14, cx=x, sy=.95)
            sphere('foot', .043, (x, -.045, .04), (.85, 2.0, .8), 'shoe', 'leg', 14, 10)
            cyl('heel', (x, .03, .0), (x, .03, .03), .022, .025, 'shoe', 'leg', 10)
            cyl('sole', (x, -.05, .0), (x, -.05, .008), .042, .042, 'sole', 'leg', 14)
            lathe('bootfur', [(.045, .245), (.05, .275)], 'fur', 'leg', seg=14, cx=x) if fem else None
        elif shoe == 'sneaker':
            sphere('foot', .047, (x, -.04, .045), (.85, 2.05, .85), 'shoe', 'leg', 14, 10)
            cyl('sole', (x, -.04, .0), (x, -.04, .022), .05, .05, 'white', 'leg', 14, sy=1.95)
            box('swoosh', (x + s * .04, -.03, .045), (.004, .06, .012), 'white', 'leg', (.3, 0, 0))
        else:   # leather shoe
            sphere('foot', .045, (x, -.045, .035), (.82, 2.1, .7), 'shoe', 'leg', 14, 10)
            cyl('sole', (x, -.045, .0), (x, -.045, .012), .047, .047, 'dark', 'leg', 14, sy=2.0)

def skirt(fem):
    lathe('skirt', [(.26, .6), (.23, .72), (.19, .86), (.18, .9)], 'trim', 'hips', seg=24, sy=.8, rf=lambda a, z: 1 + .04 * math.sin(a * 12) * (.9 - z) * 3)

def bag(kind, fem):
    if kind == 'shoulder':
        box('bagbody', (-.215, .02, .93), (.06, .22, .16), 'bag', 'torso', bev=.015)
        box('bagflap', (-.248, .02, .97), (.008, .2, .08), 'bag', 'torso', bev=.004)
        tube('strap', [(-.21, .0, .99), (-.17, -.06, 1.15), (-.06, -.15, 1.3), (.08, -.12, 1.4), (.15, .0, 1.38), (.12, .1, 1.25), (-.1, .13, 1.05), (-.21, .05, .99)], .006, 'dark', 'torso')
    elif kind == 'tote':   # paper shopping bag in the right hand
        x = -J['wr'][0] * (.92 if fem else 1.08) - .01
        box('shopbag', (x - .03, -.02, .66), (.05, .2, .22), 'bag', 'arm', bev=.004)
        box('shoplogo', (x - .057, -.02, .67), (.002, .08, .08), 'scarf', 'arm')
        tube('handle', [(x - .03, -.08, .77), (x - .02, -.04, .8), (x - .02, .0, .8), (x - .03, .04, .77)], .005, 'dark', 'arm')
    elif kind == 'backpack':
        box('pack', (0, .2, 1.14), (.26, .12, .34), 'bag', 'torso', bev=.03)
        box('packpocket', (0, .265, 1.06), (.18, .03, .14), 'trim', 'torso', bev=.012)
        for s in (-1, 1): tube('pstrap', [(s * .1, .15, 1.32), (s * .12, -.06, 1.4), (s * .13, -.16, 1.25), (s * .13, -.15, 1.05), (s * .1, .15, 1.0)], .008, 'dark', 'torso')
    elif kind == 'cup':   # takeaway cocoa in the left hand
        x = J['wr'][0] * (.92 if fem else 1.08) + .01
        cyl('cup', (x, -.05, .74), (x, -.05, .84), .028, .035, 'white', 'arm', 14)
        cyl('lid', (x, -.05, .84), (x, -.05, .855), .037, .033, 'trim', 'arm', 14)
        cyl('sleevec', (x, -.05, .77), (x, -.05, .81), .033, .036, 'bag', 'arm', 14)

# ---------- weights: smooth blends at the joints so cloth bends instead of breaking ----------
def sm(e0, e1, v):
    t = min(1, max(0, (v - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def weights(co, wk):
    x, y, z = co
    side = 'L' if x > 0 else 'R'
    if wk == 'head':
        return {'head': 1.}
    if wk == 'neck':
        t = sm(1.39, 1.47, z); return {'head': t, 'spine': 1 - t}
    if wk == 'hips':
        return {'hips': 1.}
    if wk == 'torso':
        if z < .86:   # coat skirt: follows the hips, a bit of the thigh on its side so legs don't poke through
            k = sm(.86, .5, z) * .35 * min(1, abs(x) / .12)
            return {'hips': 1 - k, 'thigh.' + side: k}
        t = sm(.96, 1.1, z); return {'spine': t, 'hips': 1 - t}
    if wk == 'arm':
        if z < .8:   # things held in the hand
            return {'forearm.' + side: 1.}
        sh = Vector((J['shx'] * (1 if x > 0 else -1), 0, SH)); el = Vector((J['elb'][0] * (1 if x > 0 else -1), 0, J['elb'][1]))
        d = (Vector(co) - sh).length; L = (el - sh).length
        if d < .07 and z > SH - .06:
            t = sm(.02, .075, d); return {'upperarm.' + side: t, 'spine': 1 - t}
        t = sm(L - .05, L + .05, d); return {'forearm.' + side: t, 'upperarm.' + side: 1 - t}
    if wk == 'leg':
        if z > .82:
            t = sm(.92, .82, z); return {'thigh.' + side: t, 'hips': 1 - t}
        t = sm(J['knee'] + .05, J['knee'] - .05, z)
        if z < .13:
            f = sm(.1, .02, z) * sm(-.02, -.06, y)   # toe region bends at the ball of the foot
            return {'foot.' + side: 1.} if y < -.0 and z < .1 else {'shin.' + side: 1.}
        return {'shin.' + side: t, 'thigh.' + side: 1 - t}
    return {'spine': 1.}

# ---------- variants ----------
VARIANTS = {
    'w_long':   dict(fem=1, hair='long', hat=None,     coat='long',   scarf=1, pants='tights', shoe='boot',    hands='skin',   bag='shoulder'),
    'm_puffer': dict(fem=0, hair='short', hat='beanie', coat='puffer', scarf=0, pants='jeans',  shoe='sneaker', hands='skin',   bag='backpack'),
    'w_puffer': dict(fem=1, hair='bob', hat='muff',     coat='puffer', scarf=0, pants='tights', shoe='boot',    hands='mitten', bag='tote', skirt=1),
    'm_over':   dict(fem=0, hair='short', hat=None,     coat='over',   scarf=1, pants='slacks', shoe='leather', hands='skin',   bag='tote'),
    'w_parka':  dict(fem=1, hair='pony', hat=None,      coat='parka',  scarf=0, pants='jeans',  shoe='boot',    hands='skin',   bag='cup', hood=1),
    'm_short':  dict(fem=0, hair='short', hat='cap',    coat='short',  scarf=1, pants='slacks', shoe='sneaker', hands='mitten', bag='cup'),
}

# armature
ad = bpy.data.armatures.new('PersonRig'); rig = bpy.data.objects.new('People', ad); scn.collection.objects.link(rig)
sel(rig); bpy.ops.object.mode_set(mode='EDIT'); eb = ad.edit_bones
def bone(n, h, t, par=None):
    b = eb.new(n); b.head = h; b.tail = t; b.roll = 0
    if par: b.parent = eb[par]
bone('root', (0, 0, 0), (0, 0, .1)); bone('hips', (0, 0, .88), (0, 0, 1.0), 'root'); bone('spine', (0, 0, 1.0), (0, 0, 1.36), 'hips'); bone('head', (0, 0, 1.42), (0, 0, 1.68), 'spine')
for s, side in ((1, 'L'), (-1, 'R')):
    x = J['hipx'] * s
    bone('thigh.' + side, (x, 0, .9), (x, 0, J['knee']), 'hips'); bone('shin.' + side, (x, 0, J['knee']), (x, 0, J['ank']), 'thigh.' + side)
    bone('foot.' + side, (x, 0, J['ank']), (x, -.11, .02), 'shin.' + side)
    bone('upperarm.' + side, (J['shx'] * s, 0, SH), (J['elb'][0] * s, .01, J['elb'][1]), 'spine')
    bone('forearm.' + side, (J['elb'][0] * s, .01, J['elb'][1]), (J['wr'][0] * s, -.01, J['wr'][1]), 'upperarm.' + side)
bpy.ops.object.mode_set(mode='OBJECT')
BONES = [b.name for b in ad.bones]

for vn, V in VARIANTS.items():
    PARTS.clear()
    fem = V['fem']
    head(fem, V['hair'], V['hat'])
    torso(V['coat'], fem, V['scarf'], V.get('hood'))
    arms(V['coat'], fem, V['hands'])
    if V.get('skirt'): skirt(fem)
    legs(V['pants'], V['shoe'], fem, V['coat'] in ('long', 'over'))
    bag(V['bag'], fem)
    for o in PARTS:
        wk = o['wk']; vg = {b: o.vertex_groups.new(name=b) for b in BONES}
        for v in o.data.vertices:
            for b, w in weights(o.matrix_world @ v.co, wk).items():
                if w > 1e-3: vg[b].add([v.index], w, 'REPLACE')
    bpy.ops.object.select_all(action='DESELECT')
    for o in PARTS: o.select_set(True)
    bpy.context.view_layer.objects.active = PARTS[0]; bpy.ops.object.join()
    o = bpy.context.object; o.name = vn; o.data.name = vn
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.object.mode_set(mode='OBJECT')
    o.parent = rig; md = o.modifiers.new('arm', 'ARMATURE'); md.object = rig
    print(vn, len(o.data.polygons), 'faces')

# ---------- animation ----------
rig.animation_data_create()
for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
def act(name, keys, loc=None, n=24):
    a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data.action = a
    for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
    for bn, seq in keys.items():
        for f, r in seq:
            rig.pose.bones[bn].rotation_euler = r; rig.pose.bones[bn].keyframe_insert('rotation_euler', frame=f)
    for f, l in (loc or []):
        rig.pose.bones['root'].location = l; rig.pose.bones['root'].keyframe_insert('location', frame=f)
def X(a): return (a, 0, 0)
# natural walk: heel strike -> passing -> push-off, knee bends on swing, foot rolls, hips sway, shoulders counter-rotate
act('Walk', {
 'thigh.L': [(0, X(-.4)), (6, X(-.05)), (12, X(.34)), (18, X(-.18)), (24, X(-.4))],
 'thigh.R': [(0, X(.34)), (6, X(-.18)), (12, X(-.4)), (18, X(-.05)), (24, X(.34))],
 'shin.L':  [(0, X(.05)), (3, X(.18)), (6, X(.08)), (12, X(.2)), (16, X(.95)), (20, X(.55)), (24, X(.05))],
 'shin.R':  [(0, X(.2)), (4, X(.95)), (8, X(.55)), (12, X(.05)), (15, X(.18)), (18, X(.08)), (24, X(.2))],
 'foot.L':  [(0, X(.25)), (3, X(0)), (10, X(-.1)), (13, X(-.45)), (18, X(.1)), (24, X(.25))],
 'foot.R':  [(0, X(-.1)), (1, X(-.45)), (6, X(.1)), (12, X(.25)), (15, X(0)), (22, X(-.1)), (24, X(-.1))],
 'upperarm.L': [(0, (.28, 0, -.05)), (12, (-.26, 0, -.05)), (24, (.28, 0, -.05))],
 'upperarm.R': [(0, (-.26, 0, .05)), (12, (.28, 0, .05)), (24, (-.26, 0, .05))],
 'forearm.L': [(0, X(-.1)), (12, X(-.42)), (24, X(-.1))], 'forearm.R': [(0, X(-.42)), (12, X(-.1)), (24, X(-.42))],
 'hips':  [(0, (0, .035, -.07)), (12, (0, -.035, .07)), (24, (0, .035, -.07))],
 'spine': [(0, (.04, -.03, .1)), (12, (.04, .03, -.1)), (24, (.04, -.03, .1))],
 'head':  [(0, (-.03, 0, -.05)), (12, (-.03, 0, .05)), (24, (-.03, 0, -.05))]},
 loc=[(0, (0, 0, -.012)), (6, (0, 0, .018)), (12, (0, 0, -.012)), (18, (0, 0, .018)), (24, (0, 0, -.012))])
# holding a bag/cup: the hand-carry arm swings less (separate clip so carriers look right)
act('WalkCarry', {
 'thigh.L': [(0, X(-.36)), (6, X(-.05)), (12, X(.3)), (18, X(-.16)), (24, X(-.36))],
 'thigh.R': [(0, X(.3)), (6, X(-.16)), (12, X(-.36)), (18, X(-.05)), (24, X(.3))],
 'shin.L':  [(0, X(.05)), (3, X(.16)), (6, X(.08)), (12, X(.18)), (16, X(.85)), (20, X(.5)), (24, X(.05))],
 'shin.R':  [(0, X(.18)), (4, X(.85)), (8, X(.5)), (12, X(.05)), (15, X(.16)), (18, X(.08)), (24, X(.18))],
 'foot.L':  [(0, X(.22)), (3, X(0)), (10, X(-.1)), (13, X(-.4)), (18, X(.1)), (24, X(.22))],
 'foot.R':  [(0, X(-.1)), (1, X(-.4)), (6, X(.1)), (12, X(.22)), (15, X(0)), (22, X(-.1)), (24, X(-.1))],
 'upperarm.L': [(0, (.1, 0, -.04)), (12, (-.05, 0, -.04)), (24, (.1, 0, -.04))],
 'upperarm.R': [(0, (-.08, 0, .1)), (12, (.08, 0, .1)), (24, (-.08, 0, .1))],
 'forearm.L': [(0, X(-.75)), (24, X(-.75))], 'forearm.R': [(0, X(-.05)), (24, X(-.05))],
 'hips':  [(0, (0, .03, -.06)), (12, (0, -.03, .06)), (24, (0, .03, -.06))],
 'spine': [(0, (.03, -.025, .08)), (12, (.03, .025, -.08)), (24, (.03, -.025, .08))],
 'head':  [(0, (-.03, 0, -.04)), (12, (-.03, 0, .04)), (24, (-.03, 0, -.04))]},
 loc=[(0, (0, 0, -.01)), (6, (0, 0, .015)), (12, (0, 0, -.01)), (18, (0, 0, .015)), (24, (0, 0, -.01))])
# browsing a stall: weight on one leg, leaning in, looking around, one hand reaching / pointing
act('Browse', {
 'hips': [(0, (0, 0, .12)), (96, (0, 0, .12))], 'thigh.L': [(0, (-.05, 0, .06)), (96, (-.05, 0, .06))], 'shin.L': [(0, X(.12)), (96, X(.12))], 'foot.L': [(0, X(-.06)), (96, X(-.06))],
 'spine': [(0, (.1, 0, -.06)), (30, (.14, .03, .04)), (60, (.12, -.02, -.1)), (96, (.1, 0, -.06))],
 'head': [(0, (.12, 0, .1)), (24, (.2, .04, -.15)), (48, (.1, -.03, .3)), (72, (.22, 0, .05)), (96, (.12, 0, .1))],
 'upperarm.R': [(0, (-.5, 0, .12)), (20, (-.75, 0, .1)), (40, (-.75, 0, .1)), (60, (-.4, 0, .12)), (96, (-.5, 0, .12))],
 'forearm.R': [(0, X(-.7)), (20, X(-.45)), (40, X(-.5)), (60, X(-.8)), (96, X(-.7))],
 'upperarm.L': [(0, (0, 0, -.06)), (96, (0, 0, -.06))], 'forearm.L': [(0, X(-.15)), (96, X(-.15))]}, n=96)
act('Idle', {'spine': [(0, X(0)), (36, X(-.02)), (72, X(0))], 'head': [(0, (0, 0, 0)), (24, (.03, .04, .12)), (54, (-.01, -.02, -.1)), (72, (0, 0, 0))],
 'hips': [(0, (0, 0, -.06)), (72, (0, 0, -.06))], 'thigh.R': [(0, (-.04, 0, -.05)), (72, (-.04, 0, -.05))], 'shin.R': [(0, X(.1)), (72, X(.1))],
 'upperarm.L': [(0, (0, 0, -.07)), (36, (0, 0, -.1)), (72, (0, 0, -.07))], 'upperarm.R': [(0, (0, 0, .07)), (36, (0, 0, .1)), (72, (0, 0, .07))],
 'forearm.L': [(0, X(-.15)), (72, X(-.15))], 'forearm.R': [(0, X(-.15)), (72, X(-.15))]}, n=72)
rig.animation_data.action = None
for pb in rig.pose.bones: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
for a in bpy.data.actions:
    tr = rig.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, 0, a); tr.mute = True
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_skins=True, export_apply=False)
print('DONE')
