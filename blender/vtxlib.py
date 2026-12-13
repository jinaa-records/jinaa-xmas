import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
R = random.Random(21)
scn = bpy.context.scene
def lin(h):
    c = [(h >> 16) & 255, (h >> 8) & 255, h & 255]
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c) + (1.,)
def V(x, y, z): return Vector((x, -z, y))

BM = {}
K = .6
def qs(n, lo): return max(lo, int(round(n * K)))
def bm_for(m):
    if m not in BM:
        b = bmesh.new(); b.loops.layers.color.new('Color'); BM[m] = b
    return BM[m]
def mtx(loc, rot=(0, 0, 0), sc=(1, 1, 1)):
    # rot given in three frame (rx, ry, rz) -> blender (rx, -rz, ry)
    e = Euler((rot[0], -rot[2], rot[1]), 'XYZ')
    return Matrix.Translation(V(*loc)) @ e.to_matrix().to_4x4() @ Matrix.Diagonal((sc[0], sc[2], sc[1], 1))
def paint(b, verts, col, smooth=True):
    cl = b.loops.layers.color['Color']; c = lin(col); fs = set()
    for v in verts: fs.update(v.link_faces)
    for f in fs:
        f.smooth = smooth
        for l in f.loops: l[cl] = c
def sph(loc, r, col, m='m', seg=10, ring=7, sc=(1, 1, 1), rot=(0, 0, 0)):
    b = bm_for(m); g = bmesh.ops.create_uvsphere(b, u_segments=qs(seg, 5), v_segments=qs(ring, 3), radius=r, matrix=mtx(loc, rot, sc)); paint(b, g['verts'], col)
def cyl(loc, r1, r2, h, col, m='m', seg=10, rot=(0, 0, 0), sc=(1, 1, 1), smooth=True):
    # loc is the BOTTOM centre (three frame), axis along local y
    b = bm_for(m); M_ = mtx(loc, rot, sc) @ Matrix.Translation((0, 0, h / 2))
    g = bmesh.ops.create_cone(b, cap_ends=True, cap_tris=False, segments=qs(seg, 4), radius1=r1, radius2=r2, depth=h, matrix=M_); paint(b, g['verts'], col, smooth)
def box(loc, s, col, m='m', rot=(0, 0, 0)):
    b = bm_for(m); g = bmesh.ops.create_cube(b, size=1, matrix=mtx(loc, rot, s)); paint(b, g['verts'], col, False)
def torus(loc, R_, r, col, m='m', su=14, sv=6, rot=(0, 0, 0), arc=2 * math.pi, sc=(1, 1, 1)):
    su, sv = qs(su, 3), qs(sv, 3)
    b = bm_for(m); M_ = mtx(loc, rot, sc); vs = []; grid = []
    full = arc >= 2 * math.pi - 1e-6; nu = su if full else su + 1
    for i in range(nu):
        a = i / su * arc; row = []
        for j in range(sv):
            t = j / sv * 2 * math.pi; rr = R_ + r * math.cos(t)
            row.append(b.verts.new(M_ @ Vector((math.cos(a) * rr, math.sin(a) * rr, r * math.sin(t))))); vs.append(row[-1])
        grid.append(row)
    for i in range(nu if full else nu - 1):
        for j in range(sv):
            b.faces.new((grid[i][j], grid[(i + 1) % nu][j], grid[(i + 1) % nu][(j + 1) % sv], grid[i][(j + 1) % sv]))
    paint(b, vs, col)
def lathe(loc, prof, col, m='m', seg=14, rf=None, cap=True, colf=None):
    """prof [(r, y)] in three frame; colf(i_ring, j) optional per-face colour"""
    seg = qs(seg, 6)
    b = bm_for(m); M_ = mtx(loc); rings = []
    for k, (r, y) in enumerate(prof):
        ring = []
        for j in range(seg):
            a = j / seg * 2 * math.pi; q = rf(a, k) if rf else 1
            ring.append(b.verts.new(M_ @ Vector((math.cos(a) * r * q, math.sin(a) * r * q, y))))
        rings.append(ring)
    cl = b.loops.layers.color['Color']; fs = []
    for k in range(len(rings) - 1):
        for j in range(seg):
            f = b.faces.new((rings[k][j], rings[k][(j + 1) % seg], rings[k + 1][(j + 1) % seg], rings[k + 1][j])); f.smooth = True
            c = lin(colf(k, j) if colf else col)
            for l in f.loops: l[cl] = c
    if cap:
        f = b.faces.new(rings[0][::-1]); c = lin(col)
        for l in f.loops: l[cl] = c
def star(loc, r, col, m='g', depth=.02, rot=(0, 0, 0)):
    b = bm_for(m); M_ = mtx(loc, rot); top = []; bot = []
    for i in range(10):
        a = i / 10 * 2 * math.pi + math.pi / 2; rr = r if i % 2 == 0 else r * .45
        p = Vector((math.cos(a) * rr, 0, math.sin(a) * rr))
        top.append(b.verts.new(M_ @ (p + Vector((0, -depth / 2, 0))))); bot.append(b.verts.new(M_ @ (p + Vector((0, depth / 2, 0)))))
    ct = b.verts.new(M_ @ Vector((0, -depth, 0))); cb = b.verts.new(M_ @ Vector((0, depth, 0)))
    for i in range(10):
        j = (i + 1) % 10
        b.faces.new((top[i], top[j], ct)); b.faces.new((bot[j], bot[i], cb)); b.faces.new((top[j], top[i], bot[i], bot[j]))
    paint(b, top + bot + [ct, cb], col, False)

