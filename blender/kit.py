import bpy, bmesh, math, sys
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)
def mat(name, col, rough=.7, metal=0., emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(col), 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1); b.inputs['Emission Strength'].default_value = 3
    return m
TINT = mat('tint', 0xffffff, .6)       # recoloured per building in the game
SNOW = mat('snow', 0xf4f7ff, .9)
IRON = mat('iron', 0x2b2c34, .45, .6)
WOOD = mat('wood', 0x7a4a2c, .8)
PINE = mat('pine', 0x2a7a52, .85)
RED = mat('red', 0xd1263f, .5)
GOLD = mat('gold', 0xe0b050, .35, .7)
GLASS = mat('glass', 0xffe0a8, .3, emit=0xffc070)

def sel(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply(o):
    sel(o); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
def box(sx, sy, sz, loc, bev=0.0, seg=2):
    # sx along X, sy = depth out of the wall (Blender -Y), sz = height ; loc given as (x, out, z)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(loc[0], -loc[1], loc[2]))
    o = bpy.context.object; o.scale = (sx, sy, sz)
    if bev:
        m = o.modifiers.new('b', 'BEVEL'); m.width = bev; m.segments = seg; m.limit_method = 'ANGLE'
    apply(o); return o
def cyl(r, depth, loc, rot=(0, 0, 0), m=None, v=10):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, vertices=v, location=(loc[0], -loc[1], loc[2]), rotation=rot)
    o = bpy.context.object; apply(o); return o
def join(name, objs, m, smooth=False):
    sel(objs[0])
    for o in objs[1:]: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1: bpy.ops.object.join()
    o = bpy.context.object; o.name = name; o.data.name = name
    o.data.materials.clear(); o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = smooth
    if smooth:
        bpy.ops.object.shade_auto_smooth() if hasattr(bpy.ops.object, 'shade_auto_smooth') else None
    return o

# window: 1.1 wide, 1.75 tall, origin = window centre on the wall surface
W, H = 1.1, 1.75
fr = [box(.1, .07, H + .18, (-W / 2 - .05, .035, 0), .015), box(.1, .07, H + .18, (W / 2 + .05, .035, 0), .015),
      box(W + .3, .1, .14, (0, .05, H / 2 + .12), .02), box(W + .42, .14, .05, (0, .07, H / 2 + .21), .015),
      box(.16, .09, .16, (0, .045, H / 2 + .08), .02)]
join('frame', fr, TINT)
join('sill', [box(W + .36, .2, .07, (0, .1, -H / 2 - .06), .02), box(.08, .1, .12, (-W / 2, .05, -H / 2 - .15), .01), box(.08, .1, .12, (W / 2, .05, -H / 2 - .15), .01)], TINT)
ss = box(W + .3, .17, .05, (0, .1, -H / 2 - .005), .02, 3)
join('sillsnow', [ss], SNOW, True)
# shutters-like mullion cross in 3D
join('mullion', [box(.04, .03, H, (0, .015, 0)), box(W, .03, .04, (0, .015, .3))], TINT)

# balcony (origin = wall, top of slab at z=0), 1.9 wide
BW = 1.9
join('balc', [box(BW, .62, .1, (0, .31, -.05), .02), box(BW - .2, .08, .16, (0, .58, -.16), .02)], TINT)
rail = [box(BW, .035, .035, (0, .6, .82), .008), box(.035, .6, .035, (-BW / 2 + .02, .3, .82), .008), box(.035, .6, .035, (BW / 2 - .02, .3, .82), .008)]
for i in range(15):
    x = -BW / 2 + .06 + i * (BW - .12) / 14
    rail.append(cyl(.012, .8, (x, .6, .41), m=IRON, v=6))
for s in (-1, 1):
    for k in range(3):
        rail.append(cyl(.012, .8, (s * (BW / 2 - .02), .1 + k * .2, .41), m=IRON, v=6))
join('rail', rail, IRON)
join('balcsnow', [box(BW - .05, .55, .06, (0, .3, .02), .025, 3), box(BW, .06, .04, (0, .6, .855), .015)], SNOW, True)

# flower box with mini pines (origin wall, under window)
join('fbox', [box(1.05, .24, .24, (0, .14, -.12), .015)], WOOD)
pines = []
for i in range(4):
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=.09, radius2=0, depth=.38, location=(-.38 + i * .25, -.14, .17))
    pines.append(bpy.context.object)
for p in pines: apply(p)
join('fpine', pines, PINE)
join('fsnow', [box(1.0, .2, .04, (0, .14, .01), .015, 3)], SNOW, True)

# door wreath (origin centre, on the door)
bpy.ops.mesh.primitive_torus_add(major_radius=.26, minor_radius=.07, major_segments=24, minor_segments=8, location=(0, -.05, 0), rotation=(math.pi / 2, 0, 0))
wr = bpy.context.object; apply(wr)
bm = bmesh.new(); bm.from_mesh(wr.data)
for v in bm.verts:
    a = math.atan2(v.co.z, v.co.x); k = 1 + .18 * math.sin(a * 18) * math.cos(v.co.y * 40)
    v.co.x *= k; v.co.z *= k
bm.to_mesh(wr.data); bm.free()
join('wreath', [wr], PINE, True)
bow = [box(.12, .05, .09, (-.07, .1, -.24), .02), box(.12, .05, .09, (.07, .1, -.24), .02), box(.05, .06, .06, (0, .11, -.24), .015),
       box(.04, .04, .16, (-.03, .1, -.33), .01), box(.04, .04, .16, (.03, .1, -.33), .01)]
for i in range(7):
    a = i / 7 * 6.283 + .3
    bpy.ops.mesh.primitive_uv_sphere_add(radius=.022, segments=8, ring_count=6, location=(math.cos(a) * .26, -.1, math.sin(a) * .26))
    bow.append(bpy.context.object)
for b in bow[5:]: apply(b)
join('bow', bow, RED, True)

# wall lantern sconce (origin on wall)
join('sconce', [box(.14, .04, .22, (0, .02, 0), .01), box(.03, .26, .03, (0, .15, .06), .005), box(.22, .22, .04, (0, .3, .2), .01), box(.18, .18, .03, (0, .3, -.12), .01)], IRON)
join('sconceglass', [box(.15, .15, .28, (0, .3, .04), .01)], GLASS)

# cornice moulding, 1 m long along X (stretched in game); origin = wall at its bottom
prof = [(0, 0), (.06, 0), (.06, .06), (.14, .12), (.14, .2), (.26, .26), (.32, .3), (.32, .38), (0, .38)]
me = bpy.data.meshes.new('cornice'); bm = bmesh.new()
L0 = [bm.verts.new((-.5, -y, z)) for y, z in prof]; L1 = [bm.verts.new((.5, -y, z)) for y, z in prof]
for i in range(len(prof)):
    j = (i + 1) % len(prof); bm.faces.new((L0[i], L0[j], L1[j], L1[i]))
bm.faces.new(L0[::-1]); bm.faces.new(L1)
bm.normal_update(); bm.to_mesh(me); bm.free()
co = bpy.data.objects.new('cornice', me); scn.collection.objects.link(co)
join('cornice', [co], TINT)
join('cornsnow', [box(1.0, .3, .07, (0, .16, .41), .03, 3)], SNOW, True)
# dentils under the cornice
den = [box(.06, .08, .07, (-.47 + i * .1, .04, -.035)) for i in range(10)]
join('dentil', den, TINT)

# striped awning, 1 m wide, 8 stripes: origin = wall at the top edge
def awn(name, odd, m):
    parts = []
    for i in range(8):
        if i % 2 != odd: continue
        x0 = -.5 + i / 8
        me = bpy.data.meshes.new('a'); bm = bmesh.new()
        segs = 6; rows = []
        for k in range(segs + 1):
            t = k / segs; out = .95 * t; z = -.45 * t - .08 * math.sin(t * math.pi)
            rows.append([bm.verts.new((x0, -out, z)), bm.verts.new((x0 + 1 / 8, -out, z))])
        for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
        # scalloped valance
        top = rows[-1]; zc = -.45 - .0; c = [bm.verts.new((x0 + 1 / 16 + math.cos(u / 8 * math.pi) * -1 / 16, -.95, zc - math.sin(u / 8 * math.pi) * .09 - .1)) for u in range(9)]
        f_top = [bm.verts.new((x0, -.95, zc)), bm.verts.new((x0 + 1 / 8, -.95, zc))]
        bm.faces.new([f_top[0]] + c + [f_top[1]][::-1] if False else [f_top[0], *c, f_top[1]])
        bm.normal_update(); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new('a', me); scn.collection.objects.link(o)
        so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = .015; apply(o); parts.append(o)
    join(name, parts, m)
awn('awnA', 0, TINT); awn('awnB', 1, TINT)
join('awnrod', [cyl(.025, 1.0, (0, .95, -.45), rot=(0, math.pi / 2, 0), v=8)], IRON)

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('KIT', [o.name for o in scn.objects])
