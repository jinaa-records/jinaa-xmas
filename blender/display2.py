import sys, math, random
src = open('/home/claude/xmas/blender/display.py').read()
exec(src[:src.index('# ================= CANDY CANE SHOP')])   # helpers: mat, box, cyl, sph, tor, tube, cane, lolly, wrapped, gift, jar, group
random.seed(21)
D2, ZT = .55, 2.95       # generic bay depth, frame top

def frame(name):
    F = mat('frame_tint', 0xffffff, .5); S = mat('snowd', 0xf4f7ff, .9); G = mat('glass2', 0xdff4ff, .05, alpha=.22)
    o = [box(-.1, W + .1, 0, D2 + .05, 0, Z0, F, .02), box(-.14, W + .14, 0, D2 + .1, Z0 - .05, Z0, F, .012)]
    for xx in (-.05, W + .05):
        o.append(box(xx - .05, xx + .05, D2 - .05, D2 + .04, Z0, ZT, F, .01))
    for xx in (-.05, W + .05): o.append(box(xx - .05, xx + .05, 0, D2, Z0, ZT, F))
    o += [box(-.15, W + .15, 0, D2 + .12, ZT, ZT + .12, F, .015), box(-.17, W + .17, 0, D2 + .14, ZT + .12, ZT + .17, S, .02)]
    o.append(box(0, W, .02, D2 - .02, ZT - .035, ZT, mat('lightstrip', 0xfff3d6, .3, emit=0xffe2b0, es=3.)))
    o += [box(0, W, D2 - .01, D2 - .002, Z0, ZT, G), box(-.01, 0, 0, D2, Z0, ZT, G), box(W, W + .01, 0, D2, Z0, ZT, G)]
    for i in range(34):
        t = i / 33; x = -.05 + (W + .1) * t; z = ZT - .12 - .1 * abs(math.sin(t * math.pi * 5))
        c = [0xffd27a, 0xff6b8a, 0x8fe6cf, 0xffffff][i % 4]
        o.append(sph(x, D2 + .03, z, .02, mat('fl%06x' % c, c, .2, emit=c, es=4.), seg=6))
    for i in range(26):
        t = i / 25; x = -.1 + (W + .2) * t
        o.append(sph(x, D2 + .15, ZT + .04 - .08 * abs(math.sin(t * math.pi * 4)), .06, mat('pine', 0x23704a, .8), (1.3, 1, .9), 6))
        if i % 3 == 1: o.append(sph(x, D2 + .2, ZT - .01 - .08 * abs(math.sin(t * math.pi * 4)), .026, mat('berry', 0xd1263f, .3), seg=6))
    group(name, o)
frame('bay_frame')

def floor(objs, m, bumps=0):
    objs.append(box(0, W, 0, D2 - .02, Z0, Z0 + .04, m))
    for i in range(bumps): objs.append(sph(random.uniform(.1, W - .1), random.uniform(.05, D2 - .08), Z0 + .04, random.uniform(.05, .1), m, (1, 1, .35), 8))
F0 = Z0 + .04
GD = mat('gold', 0xe2b04e, .3, .7)

# ---------- 1. toy shop ----------
T = []; floor(T, mat('cotton', 0xfbfcff, .95), 18)
BR = mat('fur', 0xb07a4a, .95); BL = mat('furlight', 0xe2c2a0, .9); EYE = mat('eye', 0x1a1210, .2)
def teddy(bx, bo, bz, s, scarf):
    q = [sph(bx, bo, bz + .3 * s, .25 * s, BR, (1, .9, 1.1), 10), sph(bx, bo + .12 * s, bz + .28 * s, .15 * s, BL, (1, .6, 1.1), 8), sph(bx, bo, bz + .7 * s, .19 * s, BR, seg=10),
         sph(bx, bo + .16 * s, bz + .66 * s, .075 * s, BL, (1.2, 1, .9), 8), sph(bx, bo + .225 * s, bz + .68 * s, .025 * s, EYE, seg=6)]
    for sd in (-1, 1):
        q += [sph(bx + sd * .14 * s, bo + .02 * s, bz + .86 * s, .07 * s, BR, (1, .6, 1), 8), sph(bx + sd * .07 * s, bo + .16 * s, bz + .75 * s, .022 * s, EYE, seg=6),
              sph(bx + sd * .27 * s, bo + .06 * s, bz + .38 * s, .09 * s, BR, (1, 1, 1.7), 8), sph(bx + sd * .14 * s, bo + .16 * s, bz + .07 * s, .1 * s, BR, (1, 1.5, .8), 8)]
    q.append(tor(bx, bo, bz + .52 * s, .14 * s, .045 * s, mat('scarf%06x' % scarf, scarf, .8)))
    q.append(sph(bx, bo + .235 * s, bz + .7 * s, .028 * s, mat('nose', 0x1a1210, .25), (1.3, .8, 1), 8))
    for sd in (-1, 1):
        q.append(sph(bx + sd * .14 * s, bo + .055 * s, bz + .86 * s, .042 * s, BL, (1, .4, 1), 8))
        q.append(sph(bx + sd * .14 * s, bo + .255 * s, bz + .07 * s, .055 * s, BL, (1, .35, 1), 8))
    q.append(box(bx + .05 * s, bx + .13 * s, bo + .1 * s, bo + .15 * s, bz + .3 * s, bz + .48 * s, mat('scarf%06x' % scarf, scarf, .8), .01))
    return q
T += teddy(1.0, .25, F0, .9, 0xd8182c) + teddy(4.75, .25, F0, .7, 0x2a9a5a)
def soldier(nx, no, nz, s):
    RD = mat('ncred', 0xc8182c, .4); BK = mat('ncblack', 0x16161c, .4); SK = mat('skin', 0xf2d2b6, .6); WH2 = mat('ncwhite', 0xffffff, .5)
    q = [cyl(nx, no, nz, .1 * s, .05 * s, BK, 12), cyl(nx - .04 * s, no, nz + .05 * s, .035 * s, .35 * s, BK, 8), cyl(nx + .04 * s, no, nz + .05 * s, .035 * s, .35 * s, BK, 8),
         cyl(nx, no, nz + .4 * s, .09 * s, .36 * s, RD, 12), cyl(nx, no, nz + .55 * s, .092 * s, .035 * s, GD, 12), sph(nx, no, nz + .9 * s, .08 * s, SK, seg=8),
         sph(nx, no + .06 * s, nz + .86 * s, .045 * s, WH2, (1.2, .6, 1), 6), cyl(nx, no, nz + .95 * s, .085 * s, .2 * s, BK, 12), cyl(nx, no, nz + 1.15 * s, .09 * s, .02 * s, GD, 12)]
    for sd in (-1, 1): q.append(cyl(nx + sd * .12 * s, no, nz + .45 * s, .03 * s, .3 * s, RD, 8))
    return q
T += soldier(2.1, .22, F0, 1.0) + soldier(3.5, .22, F0, 1.0)
# rocking horse
RH = mat('horse', 0xf4efe6, .6); RM = mat('mane', 0x6a3a22, .8)
hx, ho = 2.8, .3
T.append(tube([P(hx - .45 + .9 * t, ho, F0 + .05 + .12 * (2 * t - 1) ** 2) for t in [i / 16 for i in range(17)]], .025, (0xc8182c, 0xc8182c), ring=6, name='rock'))
T += [sph(hx, ho, F0 + .48, .13, RH, (2.0, .8, .9), 10), sph(hx + .27, ho, F0 + .66, .07, RH, (1.6, .8, .9), 8), cyl(hx + .2, ho, F0 + .48, .05, .18, RH, 8),
      sph(hx + .12, ho, F0 + .67, .04, RM, (2.5, .6, 1), 6), box(hx - .08, hx + .08, ho - .13, ho + .13, F0 + .58, F0 + .6, mat('saddle', 0xc8182c, .5))]
for sx_ in (-1, 1):
    for so in (-1, 1): T.append(cyl(hx + sx_ * .18, ho + so * .06, F0 + .13, .02, .3, RH, 6))
# drum
T += [cyl(1.7, .5, F0, .12, .16, mat('drumred', 0xd8182c, .4), 16), cyl(1.7, .5, F0 + .16, .121, .012, mat('drumskin', 0xfff6e8, .6), 16), cyl(1.7, .5, F0 - .003, .121, .012, GD, 16)]
for (x, o, z, w, d, h, c, r) in [(4.0, .3, F0, .42, .38, .3, 0xd8182c, 0xe2b04e), (4.02, .3, F0 + .3, .28, .26, .22, 0x2aa7e0, 0xffffff), (1.55, .22, F0 + .0, .3, .3, .25, 0x2a9a5a, 0xd8182c), (3.2, .45, F0, .22, .2, .16, 0xc39bff, 0xffd166)]:
    T += gift(x, o, z, w, d, h, c, r)
group('th_toy', T)

# ---------- 2. ornament shop ----------
O = []; floor(O, mat('velvetg', 0x1c5a3c, .9))
OC = [0xd8182c, 0xe2b04e, 0xc0c8d8, 0x2aa7e0, 0x2a9a5a, 0xe8558f]
def bauble(x, o, z, r, c, hang=0.):
    m = mat('orn%06x' % c, c, .15, .6 if c in (0xe2b04e, 0xc0c8d8) else .1)
    q = [sph(x, o, z, r, m, seg=10), cyl(x, o, z + r * .85, r * .3, r * .35, GD, 8)]
    if hang > 0: q.append(cyl(x, o, z + r * 1.2, .002, hang, mat('thread', 0xdddddd, .6), 4))
    return q
for rod_z in (2.6, 2.15):
    O.append(tube([P(.15, .28, rod_z), P(W - .15, .28, rod_z)], .012, (0xe2b04e, 0xe2b04e), ring=6, name='rod'))
    for i in range(14):
        x = .3 + i * (W - .6) / 13; h = .08 + .12 * ((i * 7) % 3)
        O += bauble(x, .28, rod_z - h - .06, .055 + .015 * (i % 3), OC[(i + int(rod_z * 10)) % 6], h)
# tiered bauble pyramid in the middle
for k, (r, n) in enumerate([(.42, 14), (.3, 10), (.18, 6)]):
    zz = F0 + k * .3
    O.append(cyl(2.8, .25, zz, r + .05, .03, mat('standw', 0xfffafc, .3), 24))
    for j in range(n):
        a = j / n * 6.283; O += bauble(2.8 + math.cos(a) * r * .8, .25 + math.sin(a) * r * .5, zz + .1, .07, OC[(j + k) % 6])
O += bauble(2.8, .25, F0 + 1.05, .1, 0xe2b04e)
# baskets of baubles left and right
for bx in (1.0, 4.6):
    O.append(cyl(bx, .28, F0, .26, .16, mat('wicker', 0x9a6a3a, .9), 16, r2=.3))
    for j in range(11):
        a = j / 11 * 6.283; d = .14 * (j % 2 + .4)
        O += bauble(bx + math.cos(a) * d, .28 + math.sin(a) * d * .8, F0 + .2 + (j % 3) * .03, .07, OC[(j + int(bx)) % 6])
# glittery stars standing on the floor
for i, x in enumerate((1.7, 3.8, 5.2)):
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=.12, radius2=0, depth=.03, location=P(x, .42, F0 + .2), rotation=(math.pi / 2, 0, 0)); s = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(s.data)
    for v in bm.verts:
        a = math.atan2(v.co.y, v.co.x); kk = 1 if round((a + math.pi) / (2 * math.pi) * 10) % 2 == 0 else .45; v.co.x *= kk; v.co.y *= kk
    bm.to_mesh(s.data); bm.free(); fin(s, mat('starsilver', 0xf2e6b8, .25, .7, emit=0xffd060, es=.6)); apply(s); O.append(s)
    O.append(cyl(x, .42, F0, .02, .1, GD, 8))
group('th_orn', O)

# ---------- 3. bakery ----------
K = []; floor(K, mat('linen', 0xf7efe2, .9))
GB = mat('ginger', 0xa8652e, .8); IC = mat('icing', 0xffffff, .5); CH = mat('choc', 0x5a3320, .7)
def gman(x, o, z, s=1.):
    q = [sph(x, o, z + .2 * s, .07 * s, GB, (1, .35, 1), 8), sph(x, o, z + .1 * s, .065 * s, GB, (1, .35, 1.2), 8)]
    for sd in (-1, 1):
        q += [sph(x + sd * .075 * s, o, z + .13 * s, .03 * s, GB, (1.6, .5, 1), 6), sph(x + sd * .035 * s, o, z + .03 * s, .03 * s, GB, (1, .5, 1.6), 6),
              sph(x + sd * .025 * s, o + .025 * s, z + .215 * s, .009 * s, IC, seg=6)]
    for k in range(3): q.append(sph(x, o + .025 * s, z + .14 * s - k * .035 * s, .01 * s, mat('gum%06x' % 0xd8182c, 0xd8182c, .2), seg=6))
    return q
# plate stand with gingerbread men
K.append(cyl(1.0, .25, F0, .3, .03, mat('plate', 0xffffff, .3), 24))
for i in range(5): K += gman(.75 + i * .12, .25 + (i % 2) * .05, F0 + .03, 1.)
K.append(cyl(1.0, .25, F0 + .03, .03, .5, GD, 8)); K.append(cyl(1.0, .25, F0 + .53, .22, .025, mat('plate', 0xffffff, .3), 24))
for i in range(4): K += gman(.82 + i * .12, .25, F0 + .56, .9)
# christmas cake with strawberries (centre)
K += [cyl(2.8, .25, F0, .36, .03, mat('plate', 0xffffff, .3), 28), cyl(2.8, .25, F0 + .03, .26, .2, IC, 28), cyl(2.8, .25, F0 + .23, .265, .02, mat('cream', 0xfff6ea, .5), 28)]
for j in range(12):
    a = j / 12 * 6.283; K.append(sph(2.8 + math.cos(a) * .2, .25 + math.sin(a) * .2, F0 + .27, .035, mat('straw', 0xe3203a, .35), (1, 1, 1.2), 8))
    K.append(sph(2.8 + math.cos(a + .26) * .23, .25 + math.sin(a + .26) * .23, F0 + .255, .02, mat('cream', 0xfff6ea, .5), seg=6))
K.append(box(2.72, 2.88, .2, .3, F0 + .25, F0 + .31, mat('choc', 0x5a3320, .7), .01))
# buche de noel (log cake)
lx = 4.1
K += [box(lx - .45, lx + .45, .2, .5, F0, F0 + .02, mat('board', 0x8a5a36, .8))]
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=.11, depth=.7, location=P(lx, .35, F0 + .13), rotation=(0, math.pi / 2, 0)); lg = bpy.context.object; fin(lg, CH, True); apply(lg); K.append(lg)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=.1, depth=.01, location=P(lx + .355, .35, F0 + .13), rotation=(0, math.pi / 2, 0)); e = bpy.context.object; fin(e, mat('logend', 0xc89a6a, .7)); apply(e); K.append(e)
for k in range(3): K.append(sph(lx - .2 + k * .2, .35, F0 + .245, .03, IC, (1.4, 1, .5), 6))
K += [sph(lx - .1, .35, F0 + .26, .02, mat('berry', 0xd1263f, .3), seg=6), sph(lx - .06, .35, F0 + .26, .02, mat('berry', 0xd1263f, .3), seg=6),
      sph(lx - .14, .38, F0 + .255, .04, mat('pine', 0x23704a, .8), (1.6, .5, .4), 6)]
# cupcakes row at the front
for i in range(7):
    x = 1.6 + i * .17; c = [0xff9fc0, 0xffffff, 0x8fe6cf, 0xfff0a0][i % 4]
    K += [cyl(x, .48, F0, .045, .06, mat('cupcase', 0xd8182c if i % 2 else 0x2a9a5a, .5), 10, r2=.055), sph(x, .48, F0 + .08, .052, mat('frost%06x' % c, c, .45), (1, 1, .8), 8),
          sph(x, .48, F0 + .13, .014, mat('straw', 0xe3203a, .35), seg=6)]
# bread basket & stollen
K.append(cyl(5.1, .3, F0, .25, .14, mat('wicker', 0x9a6a3a, .9), 16, r2=.29))
for j in range(4): K.append(sph(5.0 + j * .07, .27 + (j % 2) * .07, F0 + .18, .07, mat('bread', 0xc8853e, .7), (1.8, .9, .7), 8))
K.append(sph(4.5, .55, F0 + .05, .08, mat('stollen', 0xf3e4c8, .8), (2.4, 1, .7), 10))
# cookie jar on top shelf
K.append(box(.2, W - .2, 0, .25, 1.95, 1.99, mat('shelfw', 0xffffff, .4), .01))
for i, x in enumerate((.7, 2.1, 3.5, 4.9)):
    K.append(cyl(x, .13, 1.99, .09, .2, mat('glass2', 0xdff4ff, .05, alpha=.22), 16))
    for k in range(5): K.append(cyl(x, .13, 2.0 + k * .035, .06, .015, mat('cookie', 0xd9a066, .8), 12))
    K.append(cyl(x, .13, 2.19, .1, .025, mat('lidred', 0xd8182c, .4), 16))
group('th_bake', K)

# ---------- 4. snow globes & music boxes ----------
S = []; floor(S, mat('velvetb', 0x223a7a, .9))
WD = mat('wood', 0x7a4a2c, .7); GL = mat('glass2', 0xdff4ff, .05, alpha=.22); SN = mat('snowd', 0xf4f7ff, .9)
def globe(x, o, z, r):
    q = [cyl(x, o, z, r * .95, r * .45, WD, 16, r2=r * .8), cyl(x, o, z + r * .45, r * .82, r * .06, GD, 16), sph(x, o, z + r * 1.4, r, GL, seg=16),
         sph(x, o, z + r * .62, r * .78, SN, (1, 1, .25), 12), cyl(x, o, z + r * .6, r * .3, r * .7, mat('treegreen', 0x1f6a46, .8), 10, r2=0)]
    q.append(sph(x + r * .35, o, z + r * .75, r * .12, mat('housered', 0xd8182c, .5), (1, 1, .9), 6))
    for k in range(6): q.append(sph(x + random.uniform(-.6, .6) * r, o + random.uniform(-.5, .5) * r, z + r * random.uniform(1.0, 1.9), r * .03, SN, seg=4))
    return q
for x, r in [(.6, .16), (1.15, .2), (4.55, .2), (5.1, .15), (1.8, .13)]: S += globe(x, .3, F0, r)
# carousel music box (centre)
cx_, co_ = 2.95, .28
S += [cyl(cx_, co_, F0, .38, .1, WD, 24), cyl(cx_, co_, F0 + .1, .39, .02, GD, 24), cyl(cx_, co_, F0 + .12, .33, .04, mat('mbpink', 0xffb3c8, .5), 24), cyl(cx_, co_, F0 + .16, .03, .55, GD, 8),
      cyl(cx_, co_, F0 + .71, .38, .18, mat('mbtop', 0xd8182c, .5), 24, r2=.04), sph(cx_, co_, F0 + .92, .04, GD, seg=8), cyl(cx_, co_, F0 + .69, .39, .025, GD, 24)]
for j in range(6):
    a = j / 6 * 6.283; x = cx_ + math.cos(a) * .25; o = co_ + math.sin(a) * .18
    S += [cyl(x, o, F0 + .16, .008, .53, GD, 6), sph(x, o, F0 + .38 + .05 * (j % 2), .045, mat('mbhorse', 0xfff6ea, .5), (1.8, .8, .9), 8)]
# candle lanterns
for x in (3.85, 4.15):
    h = .3 if x < 4 else .22
    S += [box(x - .08, x + .08, .52 - .08, .52 + .08, F0, F0 + .02, mat('ncblack', 0x16161c, .4)), cyl(x, .52, F0 + .02, .07, h, GL, 4), cyl(x, .52, F0 + .02 + h, .09, .06, mat('ncblack', 0x16161c, .4), 4, r2=.01),
          cyl(x, .52, F0 + .02, .025, h * .45, mat('candle', 0xfff4e0, .6), 10), sph(x, .52, F0 + .05 + h * .45, .016, mat('flame', 0xffd27a, .2, emit=0xffb040, es=6.), (1, 1, 1.7), 6)]
# hanging stars
for i in range(7):
    x = .45 + i * .79; z = 2.3 + .15 * (i % 2)
    S += [cyl(x, .3, z, .002, ZT - z - .04, mat('thread', 0xdddddd, .6), 4), sph(x, .3, z, .045, mat('starsilver', 0xf2e6b8, .25, .7, emit=0xffd060, es=.6), (1, .3, 1), 6)]
group('th_globe', S)

# ---------- 5. knitwear ----------
N = []; floor(N, mat('wood', 0x7a4a2c, .7))
def torso(x, o, z, col, pat):
    q = [cyl(x, o, z, .03, .9, mat('stick', 0xf4eee0, .7), 6), cyl(x, o, z, .14, .03, mat('ncblack', 0x16161c, .4), 12)]
    bm = mat('knit%06x' % col, col, .95)
    q.append(sph(x, o, z + 1.15, .23, bm, (1, .65, 1.25), 14))
    for k in range(3): q.append(cyl(x, o, z + .92 + k * .12, .2 - .01 * (k % 2), .04, mat('knit%06x' % pat, pat, .95), 14))
    for sd in (-1, 1): q.append(cyl(x + sd * .24, o, z + .85, .055, .45, bm, 10))
    q.append(sph(x, o, z + 1.48, .07, mat('stick', 0xf4eee0, .7), seg=8))
    return q
N += torso(1.05, .25, F0, 0xc8182c, 0xffffff) + torso(4.55, .25, F0, 0x1f6a46, 0xd8182c)
# striped scarves draped over a rail
N.append(tube([P(1.9, .22, 1.95), P(3.7, .22, 1.95)], .015, (0x7a4a2c, 0x7a4a2c), ring=6, name='rail'))
for i, (x, cols) in enumerate([(2.1, (0xffffff, 0xd8182c)), (2.6, (0xffd166, 0x2a9a5a)), (3.1, (0xffffff, 0x2aa7e0)), (3.55, (0xd8182c, 0x1f6a46))]):
    pts = [P(x - .06, .22, 1.95 - .55 * t) if t < .5 else P(x + .06, .22, 1.95 - .55 * (1 - t) * 2 * .5) for t in [0]]
    leg = [P(x - .06 + .02 * math.sin(t * 3), .2, 1.94 - .7 * t) for t in [k / 10 for k in range(11)]]
    leg2 = [P(x + .06, .24, 1.94 - .55 * t) for t in [k / 10 for k in range(11)]]
    N.append(tube(leg, lambda t: .045, cols, pitch=.12, ring=8, name='scarf', width=.5)); N.append(tube(leg2, .045, cols, pitch=.12, ring=8, name='scarf'))
# santa hats on stands
for x in (2.2, 3.35):
    N += [cyl(x, .45, F0, .02, .3, mat('stick', 0xf4eee0, .7), 6), cyl(x, .45, F0 + .3, .13, .28, mat('hatred', 0xc8182c, .8), 14, r2=.01),
          tor(x, .45, F0 + .31, .13, .04, mat('fluff', 0xffffff, .95)), sph(x + .03, .45, F0 + .6, .045, mat('fluff', 0xffffff, .95), seg=8)]
# mittens and folded sweaters stack
for i, c in enumerate([0xd8182c, 0x2a9a5a, 0xffd166, 0x2aa7e0]):
    N.append(box(2.55, 3.0, .3, .62, F0 + i * .07, F0 + i * .07 + .065, mat('knit%06x' % c, c, .95), .02))
for i, (x, c) in enumerate([(1.75, 0xd8182c), (1.9, 0xd8182c), (3.85, 0xffffff), (4.0, 0xffffff)]):
    N += [sph(x, .55, F0 + .1, .05, mat('knit%06x' % c, c, .95), (1, .5, 1.6), 8), sph(x + .045, .55, F0 + .1, .02, mat('knit%06x' % c, c, .95), (1, .5, 1.5), 6),
          cyl(x, .55, F0 + .01, .045, .03, mat('knit%06x' % 0x1f6a46, 0x1f6a46, .95), 8)]
group('th_knit', N)

# ---------- 6. flowers & candles ----------
L_ = []; floor(L_, mat('moss', 0x2c5a36, .95), 10)
def poinsettia(x, o, z, s):
    q = [cyl(x, o, z, .1 * s, .14 * s, mat('potgold', 0xd9a441, .35, .6), 14, r2=.12 * s), cyl(x, o, z + .14 * s, .1 * s, .01, mat('soil', 0x3a2618, .9), 12)]
    for k, (n, rr, c, zz) in enumerate([(7, .17, 0x1f5a34, .17), (8, .13, 0xc8102e, .22), (6, .08, 0xd8182c, .25)]):
        for j in range(n):
            a = j / n * 6.283 + k * .4
            bpy.ops.mesh.primitive_uv_sphere_add(segments=6, ring_count=4, radius=1, location=P(x + math.cos(a) * rr * s * .55, o + math.sin(a) * rr * s * .55, z + zz * s))
            p = bpy.context.object; p.scale = (rr * s * .55, .028 * s, .012 * s); p.rotation_euler = (0, 0, a); fin(p, mat('leaf%06x' % c, c, .55), True); apply(p); q.append(p)
    for j in range(5): q.append(sph(x + math.cos(j * 1.3) * .015 * s, o + math.sin(j * 1.3) * .015 * s, z + .27 * s, .008 * s, mat('flcenter', 0xffd84a, .4), seg=6))
    return q
for x, o, s in [(.55, .3, 1.3), (1.3, .25, 1.0), (4.3, .28, 1.2), (5.1, .3, 1.0)]: L_ += poinsettia(x, o, F0, s)
# candles of different heights with flames on a tray
L_.append(cyl(2.8, .3, F0, .45, .02, GD, 24))
for i, (dx, do, h, c) in enumerate([(-.3, 0, .35, 0xfff4e0), (-.1, .08, .5, 0xc8182c), (.12, -.05, .42, 0xfff4e0), (.32, .06, .28, 0xc8182c), (.0, -.12, .22, 0x2a9a5a)]):
    L_ += [cyl(2.8 + dx, .3 + do, F0 + .02, .045, h, mat('cand%06x' % c, c, .6), 12), cyl(2.8 + dx, .3 + do, F0 + .02 + h, .002, .025, mat('ncblack', 0x16161c, .4), 4),
           sph(2.8 + dx, .3 + do, F0 + .06 + h, .016, mat('flame', 0xffd27a, .2, emit=0xffb040, es=6.), (1, 1, 1.8), 6)]
# small wreaths leaning on the back and pine cones
for x in (1.95, 3.7):
    L_.append(tor(x, .12, F0 + .32, .22, .06, mat('pine', 0x23704a, .8), (math.pi / 2 - .15, 0, 0)))
    for k in range(6):
        a = k / 6 * 6.283; L_.append(sph(x + math.cos(a) * .22, .17, F0 + .32 + math.sin(a) * .22, .025, mat('berry', 0xd1263f, .3), seg=6))
    L_.append(box(x - .06, x + .06, .17, .2, F0 + .08, F0 + .14, mat('bow', 0xb3122a, .45), .02))
for j in range(7):
    x = 1.7 + j * .2 + (.9 if j > 3 else 0); L_.append(sph(x, .55, F0 + .05, .045, mat('cone', 0x6a4226, .85), (1, 1, 1.4), 6))
group('th_flower', L_)

bpy.ops.wm.save_as_mainfile(filepath=OUT.replace('.glb', '.blend'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_apply=True)
print('DISPLAY2 ok')
