import bpy, sys, math
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
exec(open('/home/claude/xmas/blender/vtxlib.py').read())
K = .72
R.seed(8)

def prism(loc, w, h, d, col, m='m', ov=0.):
    """gable prism: triangle (width w, height h) in x/y, extruded along z (depth d), base centre at loc"""
    b = bm_for(m); M_ = mtx(loc)
    pts = [(-w / 2, 0), (w / 2, 0), (0, h)]
    fr = [b.verts.new(M_ @ V(x, y, d / 2)) for x, y in pts]; bk = [b.verts.new(M_ @ V(x, y, -d / 2)) for x, y in pts]
    fs = [b.faces.new(fr), b.faces.new(bk[::-1])]
    for i in range(3):
        j = (i + 1) % 3; fs.append(b.faces.new((fr[j], fr[i], bk[i], bk[j])))
    paint(b, fr + bk, col, False)
def slab(loc, w, d, t, ang, col, m='m'):
    """a roof plane: width w (down the slope), depth d (along z), thickness t, tilted ang about z"""
    box(loc, (w, t, d), col, m, rot=(0, 0, ang))

PAL = [
    dict(wall=0xf6b8c8, trim=0xffffff, shut=0x7fd4b8, door=0xc8203a, roof=0xb83a3a, plinth=0x9a8a84),
    dict(wall=0xa8e6cf, trim=0xffffff, shut=0xff8fab, door=0xf2b233, roof=0x2f7f86, plinth=0x8a948e),
    dict(wall=0xffe08a, trim=0xffffff, shut=0x4f86d8, door=0x2f5fb8, roof=0x2c3e70, plinth=0x9a9488),
    dict(wall=0x9fd2ff, trim=0xffffff, shut=0xe2394f, door=0xd02a3c, roof=0x8a3a2a, plinth=0x8a8e9a),
    dict(wall=0xd4bfff, trim=0xffffff, shut=0x2fb5a8, door=0x7a2f78, roof=0x4a5068, plinth=0x8e8a98),
    dict(wall=0xfff6ea, trim=0xffffff, shut=0x2f8f4f, door=0x2f7a4a, roof=0xc0392b, plinth=0x8a847a, timber=0xa8322e),
]
BULB = [0xff4060, 0xffd84d, 0x40c0ff, 0x60e070, 0xff8fd0, 0xffa040]

def window(x, y, z, p, face=1, w=.85, h=1.05, side=False):
    # face=+1 front (+z); for side walls we pass side=True and rotate
    ry = math.pi / 2 if side else 0
    def P(dx, dy, dz):
        if side: return (x + dz * face, y + dy, z - dx * face)
        return (x + dx, y + dy, z + dz * face)
    box(P(0, 0, .03), (w, h, .04) if not side else (.04, h, w), 0xffd59a, 'e')
    # white frame + cross mullion
    for dx, dy, sw, sh in ((0, h / 2 + .05, w + .2, .1), (0, -h / 2 - .05, w + .2, .1), (-w / 2 - .05, 0, .1, h + .2), (w / 2 + .05, 0, .1, h + .2), (0, 0, .05, h), (0, .05, w, .05)):
        box(P(dx, dy, .07), (sw, sh, .06) if not side else (.06, sh, sw), p['trim'])
    # shutters
    for s in (-1, 1):
        box(P(s * (w / 2 + .32), 0, .06), (.36, h + .05, .05) if not side else (.05, h + .05, .36), p['shut'])
        for k in range(4): box(P(s * (w / 2 + .32), -h / 2 + .15 + k * h / 4.2, .09), (.3, .03, .02) if not side else (.02, .03, .3), _shade(p['shut'], .78))
    # flower box with snow and berries / greenery
    box(P(0, -h / 2 - .2, .16), (w + .2, .2, .22) if not side else (.22, .2, w + .2), 0x8a5a36)
    box(P(0, -h / 2 - .08, .16), (w + .22, .05, .24) if not side else (.24, .05, w + .22), 0xffffff)
    for k in range(5):
        sph(P(-w / 2 + .1 + k * w / 4.5, -h / 2 - .05, .2), .06, 0x2a7a4a, seg=6, ring=4)
        sph(P(-w / 2 + .14 + k * w / 4.5, -h / 2 - .02, .26), .025, 0xd8203a, 'g', seg=5, ring=3)
def _shade(h, k):
    r, g, b = (h >> 16) & 255, (h >> 8) & 255, h & 255
    return (int(r * k) << 16) | (int(g * k) << 8) | int(b * k)

def cottage(i):
    BM.clear(); p = PAL[i]; W, D, H = 4.4, 5.0, 3.0
    box((0, H / 2, 0), (W, H, D), p['wall'])
    box((0, .22, 0), (W + .08, .44, D + .08), p['plinth'])
    for sx in (-1, 1):
        for sz in (-1, 1): box((sx * (W / 2 - .03), H / 2, sz * (D / 2 - .03)), (.16, H, .16), p['trim'])
    box((0, H - .06, 0), (W + .12, .14, D + .12), p['trim'])
    if 'timber' in p:   # half-timbering
        t = p['timber']
        for fz in (1, -1):
            for x in (-1.5, 0, 1.5): box((x, H / 2 + .2, fz * (D / 2 + .02)), (.14, H - .6, .04), t)
            box((0, 1.25, fz * (D / 2 + .02)), (W, .12, .04), t)
            for s in (-1, 1): box((s * .75, 2.15, fz * (D / 2 + .02)), (.12, 1.4, .04), t, rot=(0, 0, s * .55))
    # gable walls (triangles front/back) in wall colour + round attic window
    prism((0, H, 0), W, 1.75, D, p['wall'])
    for fz in (1, -1):
        cyl((0, H + .7, fz * (D / 2 + .01)), .32, .32, .06, p['trim'], seg=16, rot=(math.pi / 2, 0, 0))
        cyl((0, H + .7, fz * (D / 2 + .04)), .24, .24, .04, 0xffd59a, 'e', seg=16, rot=(math.pi / 2, 0, 0))
    # roof: two tiled planes + snow blanket with rounded eave drips
    ang = math.atan2(1.75, W / 2); L = math.hypot(W / 2, 1.75) + .55
    for s in (-1, 1):
        cx = s * (W / 4 + .14); cy = H + 1.75 / 2 + .1
        slab((cx, cy, 0), L, D + .7, .14, -s * ang, p['roof'])
        for k in range(6):   # tile rows
            off = -L / 2 + .25 + k * L / 6.5
            box((cx + s * math.cos(ang) * off * -1 * -1 * 1, cy - math.sin(ang) * off * 1, 0), (.04, .04, D + .7), _shade(p['roof'], .75), rot=(0, 0, -s * ang)) if False else None
        slab((cx + s * .0, cy + .14, 0), L + .05, D + .8, .16, -s * ang, 0xffffff)
        ex = s * (W / 2 + .45); ey = H + .02
        for k in range(14): sph((ex, ey + .02, -D / 2 - .35 + k * (D + .7) / 13), .13, 0xffffff, seg=7, ring=5, sc=(1, .7, 1))
        for k in range(9):  # icicles
            cyl((ex - s * .05, ey - .26, -D / 2 - .2 + k * (D + .4) / 8), .002, .035, .22 + (k % 3) * .08, 0xe6f4ff, 'g', seg=5)
    box((0, H + 1.75 + .2, 0), (.35, .22, D + .8), 0xffffff)   # ridge snow
    # colour bulbs along the front gable edges
    for s in (-1, 1):
        for k in range(9):
            t = k / 8; x = s * (W / 2 + .2) * (1 - t); y = H + .05 + 1.85 * t
            sph((x, y, D / 2 + .42), .06, BULB[(k + (s > 0) * 3) % 6], 'e', seg=6, ring=4)
    # chimney
    box((1.1, H + 1.6, -.8), (.6, 1.4, .6), 0xa8503a); box((1.1, H + 2.35, -.8), (.72, .14, .72), 0x8a8a8a)
    sph((1.1, H + 2.45, -.8), .38, 0xffffff, seg=8, ring=5, sc=(1, .4, 1))
    # front door with canopy, wreath, lantern, steps
    fz = D / 2
    box((0, 1.05, fz + .03), (1.0, 1.9, .06), p['door'])
    for k in range(2):
        for j in range(2): box((-.22 + j * .44, .6 + k * .75, fz + .07), (.32, .6, .03), _shade(p['door'], .82))
    for dx, dy, sw, sh in ((0, 2.05, 1.3, .14), (-.58, 1.0, .12, 2.0), (.58, 1.0, .12, 2.0)): box((dx, dy, fz + .06), (sw, sh, .1), p['trim'])
    sph((.32, 1.05, fz + .1), .04, 0xe2b04e, 'g', seg=6, ring=4)
    prism((0, 2.15, fz + .4), 1.6, .45, .9, p['roof']); prism((0, 2.27, fz + .4), 1.66, .42, .94, 0xffffff)
    torus((0, 1.55, fz + .1), .22, .065, 0x1f6a3a, su=14, sv=6, rot=(math.pi / 2, 0, 0))
    for k in range(8): sph((math.cos(k * .785) * .22, 1.55 + math.sin(k * .785) * .22, fz + .16), .03, 0xd8203a, 'g', seg=5, ring=3)
    for s in (-1, 1): sph((s * .07, 1.36, fz + .16), .06, 0xd8203a, seg=6, ring=4, sc=(1.3, .8, .5))
    box((.85, 1.55, fz + .12), (.18, .26, .18), 0x2a2a30, 'g'); box((.85, 1.55, fz + .12), (.12, .2, .2), 0xffc870, 'e')
    box((0, .12, fz + .45), (1.4, .24, .6), 0xb8b0a8); box((0, .28, fz + .3), (1.2, .1, .3), 0xb8b0a8)
    box((0, .26, fz + .5), (1.42, .04, .62), 0xffffff)
    # windows: two front, two per side
    for s in (-1, 1): window(s * 1.45, 1.6, fz + .0, p)
    for s in (-1, 1):
        for zz in (-1.1, 1.1): window(s * (W / 2), 1.6, zz, p, face=s, side=True)
    # snow drifts + little tree by the door
    for k in range(10):
        a = k / 10 * 6.283; sph((math.cos(a) * 2.6, .05, math.sin(a) * 2.9), .45, 0xffffff, seg=7, ring=4, sc=(1.4, .45, 1.2))
    for k, (r, h) in enumerate(((.45, .7), (.36, .6), (.25, .5))): cyl((1.55, .2 + k * .38, fz + .9), r, .02, h, 0x1f6a46, seg=8)
    sph((1.55, 1.45, fz + .9), .07, 0xffd84d, 'e', seg=6, ring=4)
    for k in range(7): sph((1.55 + math.cos(k * 2.2) * .28 * (1 - k / 9), .45 + k * .13, fz + .9 + math.sin(k * 2.2) * .28 * (1 - k / 9)), .035, BULB[k % 6], 'e', seg=5, ring=3)
    return BM

def mk(name, metal, rough, emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'; nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit: nt.links.new(ca.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    return m
MATS = {'m': mk('matte', 0, .7), 'g': mk('gloss', .4, .3), 'e': mk('glow', 0, .5, 2.)}
tot = 0
for i in range(len(PAL)):
    cottage(i)
    root = bpy.data.objects.new('cottage%d' % i, None); scn.collection.objects.link(root)
    for k, b in BM.items():
        me = bpy.data.meshes.new('c%d_%s' % (i, k)); b.normal_update(); b.to_mesh(me); b.free()
        o = bpy.data.objects.new('c%d_%s' % (i, k), me); scn.collection.objects.link(o); me.materials.append(MATS[k]); o.parent = root
        tot += sum(len(pp.vertices) - 2 for pp in me.polygons)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
print('DONE tris', tot)
