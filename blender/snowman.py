import bpy, bmesh, math, sys, random
from mathutils import Vector, noise, Matrix
OUT = sys.argv[sys.argv.index('--') + 1]
random.seed(5)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
# Blender Z up, -Y = front (three +Z)
def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def mat(name, col, rough=.6, metal=0., img=None, nrm=None, nstr=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if img:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(img); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if nrm:
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(nrm); n.image.colorspace_settings.name = 'Non-Color'
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m
SNOW = mat('snow', 0xffffff, .75, img='/tmp/sm/snow_c.png', nrm='/tmp/sm/snow_n.png', nstr=1.2)
COAL = mat('coal', 0x1a1a1e, .6); CARROT = mat('carrot', 0xf07a20, .55); TWIG = mat('twig', 0x5a3a22, .85)
FELT = mat('felt', 0x1c1c24, .9); RIBBON = mat('ribbon', 0xc8102e, .45); HOLLY = mat('holly', 0x1f6a3a, .35); BERRY = mat('berry', 0xd1203a, .25)
KNIT = mat('knit', 0xc8102e, .9, img='/tmp/sm/knit_c.png', nrm='/tmp/sm/knit_n.png', nstr=1.4)
BEANIE = mat('beanie', 0x2aa7e0, .9, img=None, nrm='/tmp/sm/knit_n.png', nstr=1.2); WHITEK = mat('whiteknit', 0xffffff, .9, nrm='/tmp/sm/knit_n.png', nstr=1.2)
MIT = mat('mitten', 0x2a9d5c, .9, nrm='/tmp/sm/knit_n.png', nstr=1.2)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def fin(o, m, smooth=True):
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    return o
def sphere_uv(o):
    # spherical UVs so the snow texture wraps
    me = o.data
    if not me.uv_layers: me.uv_layers.new()
    c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co - c; d = v.normalized()
            me.uv_layers[0].data[li].uv = (math.atan2(d.y, d.x) / math.pi * 1.5 + 1.5, math.acos(max(-1, min(1, d.z))) / math.pi * 1.5)
def snowball(r, z, flat_bot=0., flat_top=0., seed=0, name='ball'):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=4 if r > .3 else 3, radius=r)
    for v in bm.verts:
        p = v.co; n = p.normalized()
        d = noise.noise(n * 2.2 + Vector((seed, 0, 0))) * .06 + noise.noise(n * 6 + Vector((0, seed, 0))) * .022 + noise.noise(n * 18) * .008
        v.co = n * r * (1 + d)
        if v.co.z < -r * (1 - flat_bot): v.co.z = -r * (1 - flat_bot) + (v.co.z + r * (1 - flat_bot)) * .25
        if flat_top and v.co.z > r * (1 - flat_top): v.co.z = r * (1 - flat_top) + (v.co.z - r * (1 - flat_top)) * .3
        v.co.z += z
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); scn.collection.objects.link(o)
    fin(o, SNOW); sphere_uv(o); return o
def lump(r, loc, m, sc=(1, 1, 1), seed=0, sub=2):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        n = v.co.normalized(); v.co = Vector((n.x * sc[0], n.y * sc[1], n.z * sc[2])) * r * (1 + noise.noise(n * 3 + Vector((seed * 3.1, seed, 0))) * .35) + Vector(loc)
    me = bpy.data.meshes.new('l'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('l', me); scn.collection.objects.link(o); return fin(o, m, sub > 1)
def tube(pts, r, m, r_end=None, res=10):
    cu = bpy.data.curves.new('t', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for i, (q, c) in enumerate(zip(sp.bezier_points, pts)):
        q.co = c; q.handle_left_type = q.handle_right_type = 'AUTO'
        if r_end is not None: q.radius = 1 + (r_end / r - 1) * i / (len(pts) - 1)
    cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True; cu.resolution_u = 6
    o = bpy.data.objects.new('t', cu); scn.collection.objects.link(o); sel(o); bpy.ops.object.convert(target='MESH'); o = bpy.context.object; return fin(o, m)
def on_surface(cz, r, yaw, pitch, out=0.):
    """point on a ball (centre z=cz, radius r) at yaw (0=front -Y) and pitch (up +)"""
    return Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch))) * (r + out) + Vector((0, 0, cz))

def build_snowman(s=1., beanie=False, prefix='sm'):
    parts = []; S = lambda v: v * s
    b0 = snowball(S(.85), S(.75), flat_bot=.12, seed=1); b1 = snowball(S(.6), S(1.9), seed=2); b2 = snowball(S(.42), S(2.78), seed=3)
    parts += [b0, b1, b2]
    # snow collar where balls meet + a little drift at the bottom
    for z, rr in ((S(1.4), S(.5)), (S(2.42), S(.34))):
        bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=rr * .22, major_segments=28, minor_segments=10, location=(0, 0, z)); t = bpy.context.object; fin(t, SNOW); apply(t); sphere_uv(t); parts.append(t)
    drift = snowball(S(1.25), S(.0), flat_bot=.9, seed=7, name='drift'); drift.scale = (1, 1, .28); apply(drift); parts.append(drift)
    # coal eyes, smile, buttons (irregular lumps)
    for sd in (-1, 1): parts.append(lump(S(.045), on_surface(S(2.78), S(.42), sd * .32, .3, -.005), COAL, (1, .7, 1), seed=sd + 5))
    for k in range(7):
        a = (k - 3) * .14; parts.append(lump(S(.028), on_surface(S(2.78), S(.42), a, -.22 - .12 * math.cos(a * 3.4) + .12, -.004), COAL, (1, .7, 1), seed=k))
    for k in range(3): parts.append(lump(S(.05), on_surface(S(1.9), S(.6), 0, .55 - k * .42, -.01), COAL, (1, .6, 1), seed=k + 20))
    # carrot nose with rings, slightly drooped
    base = on_surface(S(2.78), S(.42), 0, .05, -.02); tip = base + Vector((0, -S(.42), -S(.05)))
    parts.append(tube([base, base.lerp(tip, .5) + Vector((0, 0, S(.01))), tip], S(.06), CARROT, r_end=S(.006)))
    for k in range(4):
        p = base.lerp(tip, .15 + k * .17)
        bpy.ops.mesh.primitive_torus_add(major_radius=S(.055) * (1 - k * .2), minor_radius=S(.004), location=p, rotation=(math.pi / 2, 0, 0)); t = bpy.context.object; fin(t, CARROT); apply(t); parts.append(t)
    # twig arms with forks (+ mittens on the small one)
    for sd in (-1, 1):
        sh = on_surface(S(1.9), S(.6), sd * 1.57, .25, -.08)
        el = sh + Vector((sd * S(.45), S(.05), S(.18))); hand = el + Vector((sd * S(.4), -S(.05), S(.28) if sd > 0 else S(.05)))
        parts.append(tube([sh, el, hand], S(.032), TWIG, r_end=S(.012)))
        for f_, a in ((.55, .7), (.85, -.6)):
            p = el.lerp(hand, f_ - .3) if f_ < .7 else el.lerp(hand, .8)
            parts.append(tube([p, p + Vector((sd * S(.12), -S(.02), S(.16) * (1 if a > 0 else -.3))), p + Vector((sd * S(.2), -S(.04), S(.24) * (1 if a > 0 else -.5)))], S(.012), TWIG, r_end=S(.004)))
        if beanie: parts.append(lump(S(.09), hand + Vector((sd * S(.02), 0, 0)), MIT, (.8, .5, 1.1), seed=sd, sub=3))
    hz = S(2.78) + S(.42) * .82
    if not beanie:
        # top hat: brim, crown with slight taper, red ribbon band + holly
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=S(.46), depth=S(.04), location=(0, 0, hz)); br = bpy.context.object
        bevm = br.modifiers.new('b', 'BEVEL'); bevm.width = S(.012); bevm.segments = 2; fin(br, FELT); apply(br); parts.append(br)
        bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=S(.29), radius2=S(.31), depth=S(.48), location=(0, 0, hz + S(.24))); cr = bpy.context.object
        bevm = cr.modifiers.new('b', 'BEVEL'); bevm.width = S(.015); bevm.segments = 2; fin(cr, FELT); apply(cr); parts.append(cr)
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=S(.295), depth=S(.09), location=(0, 0, hz + S(.075))); rb = bpy.context.object; fin(rb, RIBBON); parts.append(rb)
        for k in range(3): parts.append(lump(S(.07), (S(.18) + k * S(.05), -S(.24), hz + S(.1)), HOLLY, (1.5, .35, .7), seed=k, sub=2))
        for k in range(3): parts.append(lump(S(.025), (S(.2) + k * S(.03), -S(.29), hz + S(.13)), BERRY, seed=k + 9, sub=2))
        cr.rotation_euler = (0, 0, 0)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=S(.44), location=(0, 0, hz - S(.12))); bn = bpy.context.object
        bmx = bmesh.new(); bmx.from_mesh(bn.data); bmesh.ops.delete(bmx, geom=[v for v in bmx.verts if v.co.z < S(.0)], context='VERTS'); bmx.to_mesh(bn.data); bmx.free()
        bn.scale = (1, 1, 1.05); fin(bn, BEANIE); apply(bn); parts.append(bn)
        bpy.ops.mesh.primitive_torus_add(major_radius=S(.43), minor_radius=S(.06), major_segments=40, minor_segments=10, location=(0, 0, hz - S(.1))); t = bpy.context.object; fin(t, WHITEK); apply(t); parts.append(t)
        parts.append(lump(S(.12), (0, 0, hz + S(.34)), WHITEK, seed=3, sub=3))
    root = bpy.data.objects.new(prefix, None); scn.collection.objects.link(root)
    for o in parts: o.parent = root
    # knitted scarf (separate object so the game can show it after Jina wraps it)
    sz = S(2.42)
    bpy.ops.mesh.primitive_torus_add(major_radius=S(.37), minor_radius=S(.085), major_segments=40, minor_segments=12, location=(0, 0, sz)); sc = bpy.context.object
    sc.scale = (1, 1, 1.3); fin(sc, KNIT); apply(sc)
    me = sc.data; me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co; me.uv_layers[0].data[li].uv = (math.atan2(v.y, v.x) / math.pi * 6, (v.z - sz) * 8 + math.hypot(v.x, v.y) * 6)
    tail = []
    for k, (dx, ln, rot) in enumerate(((S(.16), S(.75), .12), (S(.0), S(.6), -.15))):
        cx_, cy_, cz_ = S(.1) + dx * .6, -S(.6) - k * S(.035), sz - ln / 2 - S(.04)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx_, cy_, cz_)); t = bpy.context.object
        t.scale = (S(.17), S(.04), ln); t.rotation_euler = (-.12, rot, 0); bv = t.modifiers.new('b', 'BEVEL'); bv.width = S(.015); bv.segments = 2

        fin(t, KNIT); apply(t); t.data.uv_layers.new()
        for poly in t.data.polygons:
            for li in poly.loop_indices:
                v = t.data.vertices[t.data.loops[li].vertex_index].co; t.data.uv_layers[0].data[li].uv = (v.x * 10, v.z * 10)
        tail.append(t)
        zb = min(v.co.z for v in t.data.vertices)
        for f in range(6):
            p = Vector((cx_ - S(.07) + f * S(.028), cy_ - S(.06), zb + S(.01)))
            tail.append(tube([p, p + Vector((0, -S(.01), -S(.07)))], S(.008), KNIT))
    for o in [sc] + tail: o.parent = root
    bpy.ops.object.select_all(action='DESELECT')
    for o in [sc] + tail: o.select_set(True)
    bpy.context.view_layer.objects.active = sc; bpy.ops.object.join(); sc = bpy.context.object; sc.name = prefix + '_scarf'
    return root

big = build_snowman(1., False, 'snowman')
small = build_snowman(.55, True, 'snowkid'); small.location = (1.35, -.4, 0)
for o in bpy.data.objects:
    if o.name.startswith('snowkid_scarf'): pass
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='JPEG', export_image_quality=88, export_apply=True)
print('DONE', sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'))
