import bpy, bmesh, math, sys, random
from mathutils import Vector, Matrix, Euler
OUT = sys.argv[sys.argv.index('--') + 1]
R = random.Random(21)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
# All positions are written in the stall's three.js local frame (x right, y up, z toward customers)
# counter top y=1.0, x -1.7..1.7, z -.25..0.85 ; back wall face z=-.475 ; shelves at y 1.55 / 2.05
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

WOOD, WOODD, CREAM, WHITE, RED, GREEN, GOLD = 0x8a5a36, 0x5a3520, 0xf6efe2, 0xfaf8f4, 0xc8102e, 0x1f7a4c, 0xe2b04e
PASTEL = [0xff9ec4, 0x9fd8ff, 0xffe28a, 0xa8ecc4, 0xd2b6ff, 0xffb88a]
BRIGHT = [0xe8344e, 0x2a9d5c, 0x2aa7e0, 0xffc93c, 0xb35cff, 0xff7a2e, 0xff5fa2, 0x29c7b8]

# ---------------- shared furniture ----------------
def shelves(cloth):
    for y in (1.55, 2.05):
        box((0, y, -.34), (3.0, .035, .26), WOOD)
        for x in (-1.35, 0, 1.35): box((x, y - .07, -.44), (.04, .12, .04), WOODD)
    # counter cloth: top runner + front drape with a contrasting trim
    box((0, 1.004, .32), (3.3, .008, 1.0), cloth)
    box((0, .86, .86), (3.3, .28, .012), cloth); box((0, .725, .865), (3.3, .03, .014), WHITE)

# ---------------- item builders (base point = where it stands) ----------------
def candy(p, col, r=.021):
    x, y, z = p; a = R.uniform(0, 3.14)
    sph((x, y, z), r, col, seg=8, ring=6, sc=(1.3, 1, 1), rot=(0, a, 0))
    ca, sa = math.cos(a), math.sin(a)
    for s in (-1, 1):
        cyl((x + ca * s * r * 1.15, y, z - sa * s * r * 1.15), r * .15, r * .75, r * .8, col, seg=6, rot=(0, a, -s * math.pi / 2))
def basket(x, z, col, w=.32, h=.12, cands=None, y=1.0):
    # woven basket: ridged lathe, alternating light/dark weave rows, rim torus + handle
    c2 = col
    lathe((x, y, z), [(w * .38, .0), (w * .45, h * .35), (w * .5, h * .75), (w * .52, h)], col, seg=18,
          rf=lambda a, k: 1 + .03 * math.cos(a * 18 + k * 1.6), colf=lambda k, j: col if (k + j // 2) % 2 else (0xffffff if col in PASTEL else 0x000000) * 0 + _shade(col, .8))
    torus((x, y + h, z), w * .52, .012, _shade(col, .85), su=20, sv=5, rot=(math.pi / 2, 0, 0))
    torus((x, y + h, z), w * .5, .01, _shade(col, .8), su=12, sv=5, rot=(0, R.uniform(-.3, .3), 0), arc=math.pi)
    # heap of wrapped sweets filling and mounding over the rim
    n = cands or 24
    for i in range(n):
        rr = math.sqrt(R.random()) * w * .45; a = R.random() * 6.283
        mound = h + .02 + (1 - (rr / (w * .45)) ** 2) * w * .3 * R.uniform(.7, 1)
        candy((x + math.cos(a) * rr, y + min(mound, h + .02 + (w * .3)) - R.uniform(0, .03), z + math.sin(a) * rr), R.choice(BRIGHT + [WHITE, 0xff9ec4]))
def _shade(h, k):
    r, g, b = (h >> 16) & 255, (h >> 8) & 255, h & 255
    return (int(r * k) << 16) | (int(g * k) << 8) | int(b * k)
def lolly(x, y, z, col, col2=WHITE, r=.05, tilt=0., yaw=0.):
    cyl((x, y, z), .005, .005, .22, WHITE, seg=6, rot=(tilt, yaw, 0))
    dx = math.sin(tilt) * .22 * math.sin(yaw); dz = math.sin(tilt) * .22 * math.cos(yaw); dy = math.cos(tilt) * .22
    cx, cy, cz = x + dx, y + dy + r * .9, z + dz
    for k, (rr, c) in enumerate(((r, col), (r * .7, col2), (r * .45, col), (r * .22, col2))):
        cyl((cx, cy, cz - .012 - k * .002), rr, rr, .024 + k * .004, c, seg=16, rot=(math.pi / 2, yaw, 0))
def cane(x, y, z, h=.26, r=.011, rot=0., c2=RED):
    n = 7
    for k in range(n):
        cyl((x, y + k * h / n, z), r, r, h / n, c2 if k % 2 else WHITE, seg=8, rot=(0, rot, 0))
    for k in range(4):
        torus((x + .032 * math.cos(rot), y + h, z - .032 * math.sin(rot)), .032, r, c2 if k % 2 else WHITE, su=3, sv=6, rot=(math.pi / 2 * 0, rot, 0), arc=math.pi / 4)
        pass
    torus((x + .032 * math.cos(rot), y + h, z - .032 * math.sin(rot)), .032, r, c2, su=8, sv=6, rot=(0, rot, 0), arc=math.pi)
def jar(x, z, h, r, y=1.0, lid=GOLD):
    cyl((x, y, z), r, r, h, 0xffffff, m='x', seg=16)
    cyl((x, y + h, z), r * .8, r * .8, .03, lid, m='g', seg=14)
    sph((x, y + h + .04, z), r * .3, lid, m='g', seg=8, ring=5, sc=(1, .6, 1))

# ---------- snow globes ----------
def globe(x, z, kind, r=.075, y=1.0, base=None):
    base = base or R.choice([0x6b3f24, 0xb3263a, 0x1f6a46, GOLD, 0x3a3f8a])
    lathe((x, y, z), [(r * 1.05, 0), (r * 1.08, r * .08), (r * .95, r * .45), (r * .72, r * .62)], base, m='g' if base == GOLD else 'm', seg=18)
    torus((x, y + r * .25, z), r * 1.02, r * .06, GOLD, m='g', su=18, sv=5, rot=(math.pi / 2, 0, 0))
    gy = y + r * .62 + r * .92
    sph((x, gy, z), r, 0xffffff, m='x', seg=18, ring=12)
    fy = y + r * .7
    cyl((x, fy, z), r * .8, r * .8, r * .14, WHITE, seg=16)          # snow floor
    for _ in range(5):   # flakes floating inside
        a, b2, rr = R.uniform(0, 6.28), R.uniform(.2, 1.4), R.uniform(.2, .8) * r
        sph((x + math.cos(a) * rr, gy + (b2 - .8) * r * .7, z + math.sin(a) * rr), r * .045, WHITE, seg=4, ring=3)
    s = r / .075; fy += r * .14
    if kind == 'snowman':
        for rr, yy in ((.026, .022), (.019, .058), (.014, .086)): sph((x, fy + yy * s, z), rr * s, WHITE, seg=10, ring=7)
        cyl((x, fy + .097 * s, z), .012 * s, .012 * s, .016 * s, 0x222228, seg=8); cyl((x, fy + .097 * s, z), .018 * s, .018 * s, .003 * s, 0x222228, seg=8)
        torus((x, fy + .072 * s, z), .014 * s, .004 * s, RED, su=10, sv=4, rot=(math.pi / 2, 0, 0))
        cyl((x, fy + .086 * s, z + .012 * s), .0025 * s, .0005, .014 * s, 0xff8a30, seg=5, rot=(math.pi / 2, 0, 0))
        for sd in (-1, 1): sph((x + sd * .005 * s, fy + .09 * s, z + .012 * s), .0022 * s, 0x111111, seg=4, ring=3)
    elif kind == 'santa':
        cyl((x, fy, z), .026 * s, .018 * s, .05 * s, RED, seg=12)
        torus((x, fy + .022 * s, z), .022 * s, .003 * s, 0x222222, su=12, sv=4, rot=(math.pi / 2, 0, 0))
        sph((x, fy + .062 * s, z), .015 * s, 0xf2c9b0, seg=10, ring=7)
        sph((x, fy + .053 * s, z + .007 * s), .013 * s, WHITE, seg=10, ring=7, sc=(1, 1.1, .8))
        cyl((x, fy + .07 * s, z), .015 * s, .002 * s, .03 * s, RED, seg=10, rot=(-.3, 0, 0))
        torus((x, fy + .072 * s, z), .015 * s, .004 * s, WHITE, su=12, sv=4, rot=(math.pi / 2, 0, 0))
        sph((x, fy + .1 * s, z - .009 * s), .005 * s, WHITE, seg=6, ring=4)
        box((x + .028 * s, fy + .012 * s, z), (.022 * s, .022 * s, .022 * s), 0x2a9d5c, rot=(0, .4, 0))
    elif kind == 'tree':
        cyl((x, fy, z), .005 * s, .005 * s, .015 * s, 0x6b3f24, seg=6)
        for k, (rr, hh) in enumerate(((.03, .035), (.024, .03), (.016, .026))):
            cyl((x, fy + .012 * s + k * .022 * s, z), rr * s, .002 * s, hh * s, 0x1f6a46, seg=10)
        star((x, fy + .09 * s, z), .009 * s, 0xffd84d)
        for k in range(6): sph((x + math.cos(k) * .016 * s, fy + (.022 + k * .007) * s, z + math.sin(k) * .016 * s), .0035 * s, BRIGHT[k], m='g', seg=5, ring=4)
    elif kind == 'house':
        box((x, fy + .018 * s, z), (.045 * s, .036 * s, .035 * s), 0xb3563a)
        for sd in (-1, 1): box((x + sd * .012 * s, fy + .045 * s, z), (.03 * s, .004 * s, .042 * s), WHITE, rot=(0, 0, sd * .65))
        box((x, fy + .016 * s, z + .018 * s), (.012 * s, .012 * s, .002), 0xffd36a, m='e')
        cyl((x - .014 * s, fy + .045 * s, z - .008 * s), .004 * s, .004 * s, .018 * s, 0x8a3b2e, seg=6)
        for k in range(2): cyl((x + .03 * s + k * .012 * s, fy, z + .01 * s), .006 * s, .0005, .02 * s, 0x1f6a46, seg=6)
    elif kind == 'reindeer':
        sph((x, fy + .03 * s, z), .022 * s, 0x8a5a36, seg=10, ring=7, sc=(1, .75, 1.35))
        for sd in (-1, 1):
            for fz in (-1, 1): cyl((x + sd * .01 * s, fy, z + fz * .016 * s), .003 * s, .003 * s, .022 * s, 0x6b4129, seg=5)
        sph((x, fy + .055 * s, z + .025 * s), .011 * s, 0x8a5a36, seg=8, ring=6)
        sph((x, fy + .053 * s, z + .036 * s), .004 * s, 0xe8203a, m='g', seg=6, ring=4)
        for sd in (-1, 1):
            cyl((x + sd * .005 * s, fy + .063 * s, z + .022 * s), .0015 * s, .0015 * s, .02 * s, 0xe9d8b8, seg=4, rot=(0, 0, -sd * .5))
            cyl((x + sd * .011 * s, fy + .074 * s, z + .022 * s), .0012 * s, .0012 * s, .01 * s, 0xe9d8b8, seg=4, rot=(0, 0, -sd * 1.2))
    elif kind == 'gifts':
        for k, (dx, dz, w, c) in enumerate(((-.015, 0, .03, RED), (.018, .006, .024, 0x2aa7e0), (0, -.016, .02, 0xffc93c))):
            box((x + dx * s, fy + w * s / 2, z + dz * s), (w * s, w * s, w * s), c, rot=(0, k * .5, 0))
            box((x + dx * s, fy + w * s / 2, z + dz * s), (w * s * 1.02, w * s * 1.02, w * s * .25), GOLD, rot=(0, k * .5, 0))
    elif kind == 'penguin':
        sph((x, fy + .028 * s, z), .02 * s, 0x1a1a22, seg=10, ring=7, sc=(1, 1.4, 1))
        sph((x, fy + .026 * s, z + .008 * s), .015 * s, WHITE, seg=10, ring=7, sc=(1, 1.4, .8))
        sph((x, fy + .06 * s, z), .013 * s, 0x1a1a22, seg=8, ring=6)
        cyl((x, fy + .058 * s, z + .012 * s), .003 * s, .0005, .008 * s, 0xffa62e, seg=5, rot=(math.pi / 2, 0, 0))
        torus((x, fy + .048 * s, z), .012 * s, .0035 * s, RED, su=10, sv=4, rot=(math.pi / 2, 0, 0))

# ---------- other goods ----------
def santahat(x, y, z, r=.075, yaw=0.):
    lathe((x, y, z), [(r, 0), (r * .8, r * 1.1), (r * .45, r * 2), (r * .12, r * 2.6), (.002, r * 2.75)], RED, seg=14,
          rf=lambda a, k: 1 + .05 * math.sin(a * 5 + k))
    torus((x, y + r * .05, z), r * .98, r * .26, WHITE, su=18, sv=7, rot=(math.pi / 2, 0, 0))
    sph((x + math.sin(yaw) * r * .3, y + r * 2.6, z + math.cos(yaw) * r * .3 * 0 - r * .25), r * .3, WHITE, seg=10, ring=7)
def head_stand(x, z, y=1.0, col=0xe8d8c8):
    cyl((x, y, z), .06, .07, .02, WOODD, seg=14); cyl((x, y + .02, z), .015, .015, .14, WOODD, seg=8)
    sph((x, y + .23, z), .085, col, seg=14, ring=10, sc=(.9, 1.08, 1))
def beanie(x, y, z, col, col2=WHITE, r=.06, rot=(0, 0, 0)):
    sph((x, y, z), r, col, seg=12, ring=7, sc=(1, .8, 1), rot=rot)
    torus((x, y - r * .1, z), r * .93, r * .2, col2 if R.random() < .5 else col, su=14, sv=5, rot=(math.pi / 2 + rot[0], rot[1], rot[2]))
    sph((x, y + r * .85, z), r * .32, col2, seg=8, ring=6)
def mitten(x, y, z, col, flip=1):
    sph((x, y, z), .035, col, seg=10, ring=7, sc=(.75, 1.2, .35))
    sph((x + flip * .03, y + .012, z), .013, col, seg=8, ring=5, sc=(1, 1.5, .8))
    cyl((x, y - .05, z), .03, .03, .018, WHITE, seg=10, sc=(1, 1, .45))
def scarfroll(x, y, z, col, col2):
    for k in range(5): cyl((x - .1 + k * .04, y + .04, z), .04, .04, .04, col if k % 2 else col2, seg=12, rot=(0, 0, math.pi / 2))
def headband(x, y, z, kind):
    torus((x, y, z), .07, .006, 0x7a1020 if kind != 'crown' else GOLD, m='g' if kind == 'crown' else 'm', su=12, sv=4, arc=math.pi)
    if kind == 'antler':
        for sd in (-1, 1):
            cyl((x + sd * .045, y + .05, z), .007, .01, .1, 0x8a5a36, seg=6, rot=(0, 0, -sd * .35))
            cyl((x + sd * .07, y + .1, z), .005, .007, .05, 0x8a5a36, seg=6, rot=(0, 0, -sd * 1.0))
            cyl((x + sd * .03, y + .11, z), .005, .006, .04, 0x8a5a36, seg=6, rot=(0, 0, sd * .3))
            sph((x + sd * .07, y, z + .01), .013, GOLD, m='g', seg=8, ring=6)
    elif kind == 'crown':
        for k in range(5):
            a = math.pi * (k + .5) / 5
            cyl((x + math.cos(a) * .07, y + math.sin(a) * .07, z), .012, .002, .045, GOLD, m='g', seg=4, rot=(0, 0, math.pi / 2 - a))
        sph((x, y + .085, z + .005), .01, 0xe8203a, m='g', seg=8, ring=6)
    elif kind == 'star':
        for sd in (-1, 1):
            cyl((x + sd * .04, y + .06, z), .002, .002, .07, 0x333333, seg=4, rot=(0, 0, -sd * .3))
            star((x + sd * .06, y + .135, z), .03, 0xffd84d)
    elif kind == 'elf':
        lathe((x, y + .02, z), [(.072, 0), (.05, .08), (.02, .16), (.003, .2)], 0x2a9d5c, seg=12)
        torus((x, y + .025, z), .072, .012, RED, su=14, sv=5, rot=(math.pi / 2, 0, 0))
        sph((x + .03, y + .2, z), .012, GOLD, m='g', seg=8, ring=6)
    elif kind == 'bow':
        for sd in (-1, 1): sph((x + sd * .03, y + .075, z), .025, RED, seg=10, ring=7, sc=(1.4, .8, .5), rot=(0, 0, sd * .4))
        sph((x, y + .072, z), .01, RED, seg=8, ring=6)
def rocket(x, y, z, col, h=.24, r=.022):
    cyl((x, y, z), r, r, h, col, seg=10); cyl((x, y + h, z), r * 1.05, .002, .05, GOLD, m='g', seg=10)
    cyl((x, y + h * .4, z), r * 1.02, r * 1.02, .02, WHITE, seg=10)
    cyl((x, y - .1, z), .003, .003, .1, 0xd8c8a0, seg=4)
def cakebox(x, y, z, s=.14, cols=(RED, 0xffc93c)):
    box((x, y + s * .35, z), (s, s * .7, s), cols[0])
    for k in range(3): box((x, y + s * .12 + k * s * .2, z + s * .502), (s * .98, s * .06, .004), cols[1])
    for i in range(3):
        for j in range(3): cyl((x - s * .3 + i * s * .3, y + s * .7, z - s * .3 + j * s * .3), .012, .012, .01, 0x333333, seg=6)
def sparklers(x, y, z):
    for k in range(14):
        a = R.uniform(0, 6.28); rr = R.uniform(0, .02)
        cyl((x + math.cos(a) * rr, y, z + math.sin(a) * rr), .002, .002, .3, 0x8a8a90, seg=4, rot=(R.uniform(-.08, .08), 0, R.uniform(-.08, .08)))
    torus((x, y + .1, z), .024, .005, RED, su=10, sv=4, rot=(math.pi / 2, 0, 0))
def mug(x, y, z, col, top='cream', r=.045):
    cyl((x, y, z), r * .85, r, r * 2, col, seg=14)
    torus((x + r * 1.05, y + r, z), r * .45, r * .12, col, su=10, sv=4, arc=math.pi * 1.2, rot=(0, 0, -math.pi * .6))
    cyl((x, y + r * 1.9, z), r * .93, r * .93, .006, 0x5a3320, seg=14)
    if top == 'cream':
        for k in range(3): cyl((x, y + r * 2 + k * r * .25, z), r * (.8 - k * .25), r * (.6 - k * .22), r * .3, WHITE, seg=12)
    elif top == 'marsh':
        for k in range(4): box((x + (k % 2 - .5) * r * .7, y + r * 2.05, z + (k // 2 - .5) * r * .7), (r * .45,) * 3, WHITE, rot=(0, k, 0))
    elif top == 'cane':
        cane(x - r * .3, y + r * 1.4, z, h=.11, r=.006)
def tin(x, y, z, col, r=.06, h=.09, band=GOLD):
    cyl((x, y, z), r, r, h, col, seg=16); cyl((x, y + h, z), r * 1.03, r * 1.03, .018, band, m='g', seg=16)
    cyl((x, y + h * .45, z), r * 1.005, r * 1.005, h * .2, WHITE, seg=16)
def ginger(x, y, z, yaw=0., tilt=-.25, s=1.):
    c = 0xa8652e
    for dx, dy, rx, ry in ((0, .12, .04, .04), (0, .065, .045, .05), (-.045, .08, .022, .022), (.045, .08, .022, .022), (-.02, .02, .02, .025), (.02, .02, .02, .025)):
        sph((x + dx * s * math.cos(yaw), y + dy * s, z - dx * s * math.sin(yaw)), 1, c, seg=8, ring=6, sc=(rx * s, ry * s, .012 * s), rot=(tilt, yaw, 0))
    for k in range(3): sph((x, y + (.05 + k * .02) * s, z + .013 * s), .006 * s, [RED, 0x2a9d5c, WHITE][k], seg=5, ring=4)
    for sd in (-1, 1): sph((x + sd * .014 * s, y + .125 * s, z + .012 * s), .004 * s, WHITE, seg=4, ring=3)
def gbhouse(x, y, z):
    box((x, y + .07, z), (.2, .14, .16), 0xa8652e)
    for sd in (-1, 1):
        box((x + sd * .055, y + .17, z), (.13, .014, .19), 0x8a4f22, rot=(0, 0, sd * .62))
        box((x + sd * .055, y + .179, z), (.13, .006, .195), WHITE, rot=(0, 0, sd * .62))
    box((x, y + .05, z + .081), (.05, .08, .004), 0x5a3320)
    for k in range(6): sph((x - .08 + k * .032, y + .14, z + .082), .008, BRIGHT[k], seg=6, ring=4)
    for sd in (-1, 1): box((x + sd * .06, y + .09, z + .081), (.035, .035, .004), 0xffd36a, m='e')
    cane(x - .12, y, z + .08, h=.12, r=.006)
def cupcake(x, y, z, col):
    cyl((x, y, z), .028, .035, .04, R.choice(PASTEL), seg=12, rf=None) if False else cyl((x, y, z), .028, .035, .04, R.choice(PASTEL), seg=12)
    for k in range(3): cyl((x, y + .04 + k * .016, z), .036 - k * .01, .03 - k * .01, .018, col, seg=12)
    sph((x, y + .095, z), .008, RED, m='g', seg=6, ring=4)
def macarons(x, y, z):
    for k in range(5):
        c = PASTEL[k % 6]
        cyl((x, y + k * .028, z), .028, .028, .011, c, seg=12); cyl((x, y + k * .028 + .011, z), .024, .024, .006, CREAM, seg=12); cyl((x, y + k * .028 + .017, z), .028, .028, .011, c, seg=12)
def flame(x, y, z):
    sph((x, y + .018, z), .009, 0xffc060, m='e', seg=6, ring=5, sc=(1, 1.9, 1))
def pillar(x, y, z, col, h, r=.035):
    cyl((x, y, z), r, r, h, col, seg=14); cyl((x, y + h, z), .002, .002, .012, 0x222222, seg=4); flame(x, y + h, z)
def jarcandle(x, y, z, glass):
    cyl((x, y, z), .04, .04, .085, glass, m='g', seg=14); cyl((x, y + .085, z), .036, .036, .003, CREAM, seg=14); flame(x, y + .085, z)
    box((x, y + .04, z + .041), (.04, .03, .002), CREAM)
def lantern(x, y, z, s=1.):
    box((x, y + .01 * s, z), (.12 * s, .02 * s, .12 * s), 0x2a2a30, m='g')
    box((x, y + .19 * s, z), (.13 * s, .02 * s, .13 * s), 0x2a2a30, m='g')
    for i in (-1, 1):
        for j in (-1, 1): box((x + i * .055 * s, y + .1 * s, z + j * .055 * s), (.012 * s, .18 * s, .012 * s), 0x2a2a30, m='g')
    box((x, y + .1 * s, z), (.11 * s, .16 * s, .11 * s), 0xffffff, m='x')
    torus((x, y + .23 * s, z), .03 * s, .006 * s, 0x2a2a30, m='g', su=10, sv=4)
    pillar(x, y + .02 * s, z, CREAM, .08 * s, .025 * s)
def advent(x, y, z):
    torus((x, y + .02, z), .13, .035, 0x1f6a46, su=20, sv=6, rot=(math.pi / 2, 0, 0))
    for k in range(16): sph((x + math.cos(k * .39) * .13, y + .05, z + math.sin(k * .39) * .13), .012, RED if k % 3 else GOLD, m='g', seg=5, ring=4)
    for k in range(4): pillar(x + math.cos(k * 1.571 + .78) * .13, y + .03, z + math.sin(k * 1.571 + .78) * .13, RED, .12, .022)
def taper(x, y, z, col):
    cyl((x, y, z), .035, .03, .02, GOLD, m='g', seg=12); cyl((x, y + .02, z), .008, .008, .06, GOLD, m='g', seg=6)
    cyl((x, y + .08, z), .012, .011, .2, col, seg=10); flame(x, y + .28, z)
def bauble(x, y, z, col, r=.045):
    sph((x, y + r, z), r, col, m='g', seg=12, ring=8)
    cyl((x, y + r * 1.95, z), r * .25, r * .25, r * .3, GOLD, m='g', seg=8)
def crate(x, z, cols, n=3, y=1.0, r=.04):
    w = n * r * 2.3
    box((x, y + .035, z), (w + .03, .07, w + .03), 0xb98a5a)
    for i in range(n):
        for j in range(n): bauble(x - w / 2 + r * 1.15 + i * r * 2.3, y + .04, z - w / 2 + r * 1.15 + j * r * 2.3, R.choice(cols), r)
def bell(x, y, z, r=.03):
    lathe((x, y, z), [(r, 0), (r * .8, r * .4), (r * .5, r * 1.1), (r * .2, r * 1.35), (.001, r * 1.4)], GOLD, m='g', seg=12)
    sph((x, y, z), r * .25, GOLD, m='g', seg=6, ring=4)
def teddy(x, y, z, s=1., col=0xb07a4a, yaw=0.):
    sph((x, y + .08 * s, z), .07 * s, col, seg=12, ring=8, sc=(1, 1.15, .9))
    sph((x, y + .2 * s, z + .005 * s), .055 * s, col, seg=12, ring=8)
    sph((x, y + .19 * s, z + .05 * s), .022 * s, 0xe2c2a0, seg=8, ring=6)
    sph((x, y + .198 * s, z + .07 * s), .008 * s, 0x221510, seg=6, ring=4)
    for sd in (-1, 1):
        sph((x + sd * .042 * s, y + .245 * s, z), .02 * s, col, seg=8, ring=6)
        sph((x + sd * .02 * s, y + .215 * s, z + .048 * s), .006 * s, 0x111111, seg=5, ring=4)
        sph((x + sd * .07 * s, y + .1 * s, z + .02 * s), .025 * s, col, seg=8, ring=6, sc=(1, 1.6, 1))
        sph((x + sd * .04 * s, y + .015 * s, z + .05 * s), .03 * s, col, seg=8, ring=6, sc=(1, .8, 1.5))
    torus((x, y + .15 * s, z), .04 * s, .012 * s, R.choice([RED, 0x2a7a52, 0x2aa7e0]), su=12, sv=5, rot=(math.pi / 2, 0, 0))
def plush_snowman(x, y, z, s=1.):
    for rr, yy in ((.07, .07), (.05, .17)): sph((x, y + yy * s, z), rr * s, WHITE, seg=12, ring=8)
    torus((x, y + .13 * s, z), .042 * s, .014 * s, R.choice([RED, 0x2aa7e0]), su=12, sv=5, rot=(math.pi / 2, 0, 0))
    cyl((x, y + .17 * s, z + .045 * s), .008 * s, .001, .04 * s, 0xff8a30, seg=6, rot=(math.pi / 2, 0, 0))
    beanie(x, y + .22 * s, z, RED, WHITE, .042 * s)
    for sd in (-1, 1): sph((x + sd * .018 * s, y + .19 * s, z + .045 * s), .006 * s, 0x111111, seg=5, ring=4)
def nutcracker(x, y, z, s=1., coat=RED):
    for sd in (-1, 1): cyl((x + sd * .018 * s, y, z), .014 * s, .014 * s, .09 * s, 0x1a1a22, seg=8)
    cyl((x, y + .09 * s, z), .04 * s, .036 * s, .1 * s, coat, seg=12)
    cyl((x, y + .125 * s, z), .041 * s, .041 * s, .012 * s, GOLD, m='g', seg=12)
    sph((x, y + .23 * s, z), .034 * s, 0xf2d0b8, seg=10, ring=7, sc=(1, 1.15, 1))
    sph((x, y + .205 * s, z + .02 * s), .028 * s, WHITE, seg=8, ring=6, sc=(1, .8, .7))
    cyl((x, y + .26 * s, z), .036 * s, .036 * s, .08 * s, 0x1a1a22, seg=12)
    cyl((x, y + .29 * s, z), .037 * s, .037 * s, .008 * s, GOLD, m='g', seg=12)
    for sd in (-1, 1): cyl((x + sd * .048 * s, y + .12 * s, z), .012 * s, .012 * s, .08 * s, coat, seg=8)
def reindeer_plush(x, y, z, s=1.):
    sph((x, y + .07 * s, z), .065 * s, 0x8a5a36, seg=12, ring=8, sc=(1, 1.1, .9))
    sph((x, y + .18 * s, z + .01 * s), .05 * s, 0x8a5a36, seg=10, ring=7)
    sph((x, y + .17 * s, z + .055 * s), .016 * s, 0xe8203a, m='g', seg=8, ring=6)
    for sd in (-1, 1):
        cyl((x + sd * .03 * s, y + .21 * s, z), .007 * s, .009 * s, .07 * s, 0xe9d8b8, seg=6, rot=(0, 0, -sd * .4))
        cyl((x + sd * .055 * s, y + .25 * s, z), .005 * s, .006 * s, .035 * s, 0xe9d8b8, seg=6, rot=(0, 0, -sd * 1.1))
        sph((x + sd * .02 * s, y + .2 * s, z + .045 * s), .006 * s, 0x111111, seg=5, ring=4)
        sph((x + sd * .035 * s, y + .015 * s, z + .04 * s), .025 * s, 0x6b4129, seg=8, ring=6, sc=(1, .8, 1.4))
def penguin_plush(x, y, z, s=1.):
    sph((x, y + .09 * s, z), .065 * s, 0x1a1a22, seg=12, ring=8, sc=(1, 1.35, .9))
    sph((x, y + .085 * s, z + .025 * s), .05 * s, WHITE, seg=12, ring=8, sc=(1, 1.35, .7))
    cyl((x, y + .15 * s, z + .06 * s), .01 * s, .001, .025 * s, 0xffa62e, seg=6, rot=(math.pi / 2, 0, 0))
    beanie(x, y + .19 * s, z, R.choice([0x2aa7e0, RED, 0xffc93c]), WHITE, .045 * s)
    for sd in (-1, 1): sph((x + sd * .022 * s, y + .16 * s, z + .05 * s), .006 * s, 0x111111, seg=5, ring=4)
def santa_doll(x, y, z, s=1.):
    cyl((x, y, z), .06 * s, .045 * s, .13 * s, RED, seg=12)
    torus((x, y + .06 * s, z), .052 * s, .008 * s, 0x1a1a22, su=12, sv=4, rot=(math.pi / 2, 0, 0))
    sph((x, y + .17 * s, z), .04 * s, 0xf2c9b0, seg=10, ring=7)
    sph((x, y + .15 * s, z + .02 * s), .036 * s, WHITE, seg=10, ring=7, sc=(1, 1.15, .7))
    santahat(x, y + .19 * s, z, .04 * s)
def gumballs(x, z, y=1.0, n=24, r=.075, h=.17):
    jar(x, z, h, r, y)
    for i in range(n):
        a = R.uniform(0, 6.28); rr = math.sqrt(R.random()) * (r - .016)
        sph((x + math.cos(a) * rr, y + .014 + (i / n) * (h - .04), z + math.sin(a) * rr), .013, R.choice(BRIGHT), m='g', seg=6, ring=4)
def ribbon_candy(x, y, z, col):
    for k in range(5): torus((x + k * .022, y + .03, z), .02, .006, col if k % 2 else WHITE, su=8, sv=4, arc=math.pi, rot=(0, 0, math.pi if k % 2 else 0))

# ---------------- the ten displays ----------------
CLOTH = [0xb3263a, 0x2a5a8a, 0x2b2f4a, 0x6b3f24, 0x1f6a46, 0x2a4f7a, 0xe8d8c0, 0x5a2a3a, 0x3a6a5a, 0xff8fb6]
def d0():   # hats & winter wear
    for k, x in enumerate((-1.3, -.85, .85, 1.3)):
        head_stand(x, .35 if k % 2 else .15); santahat(x, 1.0 + .28, .35 if k % 2 else .15, .085)
    basket(-.3, .25, 0xc8a070, .38, .1, cands=0)
    for k in range(7): beanie(-.3 + R.uniform(-.12, .12), 1.12 + R.uniform(0, .05), .25 + R.uniform(-.1, .1), R.choice([RED, 0x2a7a52, 0x2aa7e0, 0xffc93c, 0xff9ec4, WHITE, 0x7c5cbf]), WHITE, .05, rot=(R.uniform(-.5, .5), 0, R.uniform(-.5, .5)))
    for k in range(3): beanie(.3 + (k - 1) * .13, 1.04, .5, [0x2a7a52, RED, 0x7c5cbf][k], WHITE, .055)
    for y in (1.55, 2.05):
        for k in range(6): (santahat(-1.25 + k * .5, y + .02, -.34, .06) if (k + int(y * 10)) % 2 else beanie(-1.25 + k * .5, y + .07, -.34, R.choice(BRIGHT), WHITE, .055))
    # mittens on a string across the back wall
    cyl((-1.5, 2.42, -.44), .003, .003, 3.0, 0xd8c8a0, seg=4, rot=(0, 0, -math.pi / 2))
    for k in range(9): mitten(-1.4 + k * .35, 2.33, -.44, BRIGHT[k % 8], 1 if k % 2 else -1)
    scarfroll(.0, 1.0, .0, RED, WHITE); scarfroll(.3, 1.0, -.1, 0x2a7a52, 0xffc93c)
def d1():   # headbands
    kinds = ['antler', 'crown', 'star', 'elf', 'bow', 'antler', 'crown', 'star']
    for k, x in enumerate((-1.35, -.95, -.55, -.15, .25, .65, 1.05, 1.4)):
        z = .2 if k % 2 else .45
        cyl((x, 1.0, z), .05, .055, .015, WOODD, seg=12); cyl((x, 1.015, z), .008, .008, .16, WOODD, seg=6)
        sph((x, 1.2, z), .06, 0xe8d8c8, seg=12, ring=8, sc=(.9, 1, .9))
        headband(x, 1.21, z, kinds[k])
    for y in (1.55, 2.05):
        for k in range(7): headband(-1.3 + k * .43, y + .02, -.34, kinds[(k + int(y * 3)) % 5])
    # oval mirror
    lathe((1.25, 2.3, -.45), [(.0, 0), (.15, 0)], 0xd8e8f0, m='g', seg=20) if False else None
    cyl((-1.1, 2.18, -.46), .16, .16, .02, GOLD, m='g', seg=20, rot=(math.pi / 2, 0, 0), sc=(1, 1, 1.35))
    cyl((-1.1, 2.18, -.44), .14, .14, .01, 0xcfe4ee, m='g', seg=20, rot=(math.pi / 2, 0, 0), sc=(1, 1, 1.35))
def d2():   # fireworks
    for k in range(5): cakebox(-1.35 + k * .5, 1.0, .5, .16, (BRIGHT[k], BRIGHT[(k + 3) % 8]))
    for c in range(3):   # crates of rockets
        x = -1.1 + c * 1.1; box((x, 1.06, .1), (.34, .12, .2), 0xb98a5a)
        for k in range(8): rocket(x - .14 + (k % 4) * .093, 1.12, .05 + (k // 4) * .09, BRIGHT[(k + c) % 8], .2 + (k % 3) * .04)
    for k in range(4): sparklers(-1.4 + k * .9, 1.55, -.34)
    for k in range(8): rocket(-1.25 + k * .36, 2.15, -.34, BRIGHT[k], .18)
    for k in range(6): cyl((-1.3 + k * .52, 1.55, -.3), .05, .015, .14, BRIGHT[(k + 2) % 8], seg=10)   # fountains
def d3():   # hot chocolate
    lathe((1.25, 1.0, .25), [(.17, 0), (.19, .05), (.19, .28), (.17, .3)], 0xb87333, m='g', seg=18)
    torus((1.25, 1.3, .25), .17, .012, 0x8a5020, m='g', su=18, sv=5, rot=(math.pi / 2, 0, 0))
    cyl((1.25, 1.27, .25), .165, .165, .02, 0x4a2a18, seg=18)
    cyl((1.2, 1.25, .25), .008, .008, .3, 0x8a8a90, m='g', seg=6, rot=(0, 0, .5))
    tops = ['cream', 'marsh', 'cane']
    for k in range(10): mug(-1.4 + (k % 5) * .38, 1.0, .55 if k < 5 else .25, [RED, WHITE, 0x2a7a52, 0x8a5a36, 0x2a5a8a][k % 5], tops[k % 3])
    jar(.65, .5, .2, .07)
    for k in range(18): box((.65 + R.uniform(-.04, .04), 1.02 + k * .009, .5 + R.uniform(-.04, .04)), (.025,) * 3, WHITE, rot=(R.random(), R.random(), 0))
    for y in (1.55, 2.05):
        for k in range(7): tin(-1.35 + k * .45, y + .02, -.34, [RED, 0x2a7a52, 0x5a3320, 0x2a5a8a][k % 4], .055, .1)
    box((0, 2.5, -.46), (.9, .5, .03), 0x6b3f24); box((0, 2.5, -.445), (.82, .42, .01), 0x23272a)
    for k in range(4): box((-.2 + (k % 2) * .25, 2.58 - (k // 2) * .14, -.438), (.18, .02, .004), WHITE)
def d4():   # ornaments
    C = [RED, GOLD, 0xc0c8d8, 0x2aa7e0, 0x2a7a52, 0xe8558f, 0x7c5cbf, 0xffffff]
    for k in range(4): crate(-1.2 + k * .8, .45, C, 3)
    for k in range(9): bauble(-1.4 + k * .35, 1.0, .05, C[k % 8], .055)
    for y in (1.55, 2.05):
        for k in range(10): bauble(-1.35 + k * .3, y + .02, -.34, C[(k + int(y * 7)) % 8], .045 if k % 2 else .06)
    for k in range(12):   # hanging on the back wall
        x = -1.45 + k * .265; hh = .08 + (k % 3) * .06
        cyl((x, 2.5 - hh, -.43), .002, .002, hh, GOLD, seg=4); bauble(x, 2.38 - hh, -.43, C[k % 8], .04)
    for k in range(5): star((-1.2 + k * .6, 2.65, -.44), .07, 0xffd84d)
    for k in range(4): bell(-1.0 + k * .65, 1.0, .7)
def d5():   # snow globes
    kinds = ['snowman', 'santa', 'tree', 'house', 'reindeer', 'gifts', 'penguin']
    xs = [-1.35, -.9, -.45, 0, .45, .9, 1.35]
    for k, x in enumerate(xs): globe(x, .55, kinds[k], .085)
    # tiered stand in the middle row
    for k, x in enumerate((-1.1, -.37, .37, 1.1)):
        box((x, 1.06, .15), (.5, .12, .3), 0x6b3f24); globe(x - .12, .15, kinds[(k + 2) % 7], .06, y=1.12); globe(x + .12, .15, kinds[(k + 4) % 7], .06, y=1.12)
    for y in (1.55, 2.05):
        for k in range(6): globe(-1.25 + k * .5, -.34, kinds[(k + int(y * 5)) % 7], .065, y=y + .02)
def d6():   # cookies & sweets
    for px in (-1.0, .1):
        cyl((px, 1.0, .45), .3, .3, .02, WHITE, seg=20)
        for k in range(7): ginger(px + (k % 4 - 1.5) * .13, 1.02, .4 + (k // 4) * .14 - .05, 0, -.25)
    gbhouse(1.1, 1.0, .35)
    jar(-1.45, .1, .22, .08)
    for k in range(10): cyl((-1.45, 1.03 + k * .019, .1), .05, .05, .014, 0xc8884a, seg=10, rot=(R.uniform(-.4, .4), 0, R.uniform(-.4, .4)))
    for k in range(6): cupcake(-.5 + k * .14, 1.0, .05, PASTEL[k])
    macarons(.55, 1.0, .05); macarons(.65, 1.0, .1)
    for y in (1.55, 2.05):
        for k in range(6): tin(-1.25 + k * .5, y + .02, -.34, [RED, 0x2a7a52, 0x2a5a8a, GOLD][k % 4], .07, .07 + (k % 2) * .04)
        for k in range(5): ginger(-1.0 + k * .5, y + .03, -.42, 0, 0, .8)
def d7():   # candles
    C = [CREAM, RED, 0x2a7a52, CREAM, 0xe8c070, 0xff9ec4]
    for k in range(9): pillar(-1.4 + k * .21, 1.0, .55, C[k % 6], .08 + (k % 3) * .06)
    advent(.75, 1.0, .4)
    for k in range(3): lantern(-1.3 + k * .4, 1.0, .1)
    for k in range(4): taper(.2 + k * .14, 1.0, .1, [RED, CREAM, 0x2a7a52, GOLD][k])
    for k in range(3): jarcandle(1.2 + (k - 1) * .12, 1.0, .05, [0xd08a30, 0xc8304a, 0x3a8a6a][k])
    for y in (1.55, 2.05):
        for k in range(8): (jarcandle if k % 2 else lambda a, b, c, d: pillar(a, b, c, d, .09 + (k % 3) * .03))(-1.35 + k * .385, y + .02, -.34, [0xd08a30, CREAM, 0xc8304a, 0xe8c070][k % 4])
def d8():   # dolls & plush
    makers = [teddy, plush_snowman, reindeer_plush, nutcracker, penguin_plush, santa_doll]
    for k in range(7): makers[k % 6](-1.38 + k * .46, 1.0, .5 if k % 2 else .3)
    teddy(1.0, 1.0, .0, 1.6, 0xd8b088)
    for y in (1.55, 2.05):
        for k in range(7): makers[(k + int(y * 4)) % 6](-1.32 + k * .44, y + .02, -.34, .7)
def d9():   # candy
    cols = [0xff9ec4, 0x9fd8ff, 0xffe28a, 0xa8ecc4, 0xd2b6ff]
    for k in range(5): basket(-1.36 + k * .68, .5, cols[k], .34, .12, cands=17)
    # lollipop bucket + candy-cane jars + gumball jars
    lathe((-1.0, 1.0, .05), [(.09, 0), (.11, .16), (.115, .17)], 0x2aa7e0, seg=16, colf=lambda k, j: 0x2aa7e0 if j % 4 < 2 else WHITE)
    for k in range(9):
        a = k / 9 * 6.28; lolly(-1.0 + math.cos(a) * .04, 1.12, .05 + math.sin(a) * .04, BRIGHT[k % 8], WHITE, .045, tilt=.25, yaw=a)
    jar(-.4, .05, .22, .08)
    for k in range(9): cane(-.4 + math.cos(k) * .04, 1.02, .05 + math.sin(k) * .04, .27, .009, k * .7, [RED, 0x2a9d5c, RED][k % 3])
    gumballs(.2, .05); gumballs(.55, .1, n=26, r=.06, h=.14)
    for k in range(4): ribbon_candy(1.0 + (k % 2) * .16, 1.0 + (k // 2) * .015, .05 + (k // 2) * .1, BRIGHT[k])
    for y in (1.55, 2.05):
        for k in range(5):
            x = -1.2 + k * .6
            if (k + int(y * 3)) % 2: gumballs(x, -.34, y + .02, n=18, r=.055, h=.13)
            else: basket(x, -.34, cols[(k + 1) % 5], .24, .08, cands=8, y=y + .02)

FUN = [d0, d1, d2, d3, d4, d5, d6, d7, d8, d9]
mats = {}
def mk(name, metal, rough, alpha=1., emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Color'
    nt.links.new(ca.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    if emit:
        nt.links.new(ca.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    return m
MATS = {'m': mk('matte', 0, .62), 'g': mk('gloss', .45, .25), 'x': mk('glass', 0, .05, .25), 'e': mk('glow', 0, .5, 1, 2.)}
tot = 0
for i, f in enumerate(FUN):
    BM.clear(); shelves(CLOTH[i]); f()
    root = bpy.data.objects.new('booth%d' % i, None); scn.collection.objects.link(root)
    for k, b in BM.items():
        me = bpy.data.meshes.new('b%d_%s' % (i, k)); b.normal_update(); b.to_mesh(me); b.free()
        o = bpy.data.objects.new('b%d_%s' % (i, k), me); scn.collection.objects.link(o); me.materials.append(MATS[k]); o.parent = root
        n = sum(len(p.vertices) - 2 for p in me.polygons); tot += n; print('booth', i, k, n)
bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)
print('DONE tris', tot)
