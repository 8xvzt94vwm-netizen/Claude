import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3d import *
# Palace garden at first light. Sky is left clear for the names.
reset(1080, 2340, 48, True); persp((0, -20.5, 3.5), (0, 0, 7.0), 39); world('#FBE6D8', .7, '#F3C9C6')
light('SUN', (-9, -5, 7), 2.0, col='#FFE6C8', angle=.12); light('SUN', (7, -8, 5), .5, col='#FFDCE4', angle=.6)
stone = mat('stone', '#F3E4D3', .75, bump=.35, bscale=9); stone2 = mat('stone2', '#E6CDB8', .8, bump=.3, bscale=12); far = mat('far', '#F4D8CB', .95); far2 = mat('far2', '#EFC5BC', .95); gold = mat('gold', '#E0B06A', .28, 1.)
leafm = mat('leaf', '#7E9C6C', .6, sss=.15, vary=.35); leafd = mat('leafd', '#5F8060', .65, sss=.1, vary=.35); lf = leaf_mesh(1, .3, leafm); ld = leaf_mesh(1, .24, leafd)
pk = rose('#F4B8BF', '#DB7F8E', 1, 6, 'r1'); iv = rose('#FDF1E6', '#F3D2BC', 1, 6, 'r2'); bl = blossom('#FFF4F0', '#F2B4BE', 1, 5, 'b1', rows=2); lv = blossom('#D9C3E3', '#A98BC2', 1, 6, 'b2', rows=2); K = [pk, pk, iv, iv, bl, lv]
def disc(r, z, m, t=.12, at=(0, 0)): return obj(lathe([(.001, 0), (.001, t), (r - .04, t), (r, t - .04), (r, 0)], m, 96), (*at, z))
obj(mesh('g', [(-60, -30, 0), (60, -30, 0), (60, 60, 0), (-60, 60, 0)], [(0, 1, 2, 3)], stone), (0, 0, 0))
for k in range(5): tube([(math.cos(a) * (3.6 + k * 1.5), math.sin(a) * (3.6 + k * 1.5), 0) for a in (6.283 * i / 90 for i in range(90))], .02, stone2, True)
for i in range(28): a = 6.283 * i / 28; tube([(math.cos(a) * 3.6, math.sin(a) * 3.6, 0), (math.cos(a) * 9.6, math.sin(a) * 9.6, 0)], .016, stone2)
# fountain
disc(3.1, 0, stone, .16); obj(lathe([(2.7, 0), (2.72, .5), (2.85, .56), (2.88, .66), (2.8, .72), (2.5, .72), (2.44, .62), (2.42, .3), (.001, .3)], stone, 96), (0, 0, .14))
wat = mat('water', '#BFE0DC', .06, coat=.6, bump=.5, bscale=5); obj(lathe([(.001, 0), (2.45, 0)], wat, 64), (0, 0, .66))
obj(lathe([(.62, .3), (.6, .6), (.34, .75), (.26, 1.3), (.4, 1.6), (.5, 1.7), (1.35, 1.95), (1.5, 2.06), (1.46, 2.14), (1.2, 2.06), (.3, 2.0), (.24, 2.2), (.18, 2.6), (.3, 2.85), (.85, 3.02), (.92, 3.1), (.88, 3.16), (.6, 3.1), (.2, 3.08), (.15, 3.4), (.22, 3.55), (.1, 3.75), (.001, 3.95)], stone, 72))
obj(lathe([(.001, 0), (1.42, 0)], wat, 48), (0, 0, 2.09)); obj(lathe([(.001, 0), (.86, 0)], wat, 48), (0, 0, 3.12))
jet = mat('jet', '#F2FBFA', .15, trans=.0, alpha=.5)
for r0, z0, r1, z1, n in ((1.48, 2.1, 1.95, .68, 30), (.9, 3.12, 1.2, 2.12, 20)):
    for i in range(n): a = 6.283 * (i + R.random() * .3) / n; tube([((r0 + (r1 - r0) * u ** .6) * math.cos(a), (r0 + (r1 - r0) * u ** .6) * math.sin(a), z0 + .06 * math.sin(u * 3.1) - (z0 - z1) * u * u) for u in (0, .2, .4, .7, 1)], .014 * R.uniform(.6, 1.5), jet)
# balustrade behind, curving round the court
bal = lathe([(.15, 0), (.15, .08), (.09, .12), (.07, .2), (.16, .42), (.15, .55), (.07, .82), (.06, .92), (.12, .98), (.15, 1.02), (.15, 1.1)], stone, 24)
A0, A1, RB = math.radians(12), math.radians(168), 8.4; P = lambda a, z: (math.cos(a) * RB, math.sin(a) * RB * .8 + 1.4, z)
for i in range(64):
    a = A0 + (A1 - A0) * i / 63
    if abs(a - math.pi / 2) > .24: obj(bal, P(a, .18))
def box(c, d, m, bev=.03):
    x, y, z = (v / 2 for v in d); o = obj(mesh('b', [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, smooth=False), c); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2; return o
for lo, hi in ((A0, math.pi / 2 - .24), (math.pi / 2 + .24, A1)):
    for z, r in ((.09, .15), (1.36, .16)): tube([P(lo + (hi - lo) * i / 40, z) for i in range(41)], r, stone)
urn = lathe([(.001, 0), (.42, 0), (.42, .1), (.2, .2), (.16, .38), (.3, .5), (.62, .8), (.72, 1.12), (.66, 1.3), (.8, 1.42), (.82, 1.5), (.7, 1.5), (.55, 1.3), (.001, 1.2)], stone, 48)
def ped(x, y, s=1., n=34):
    box((x, y, .15 * s), (1.7 * s, 1.7 * s, .3 * s), stone); box((x, y, 1.05 * s), (1.25 * s, 1.25 * s, 1.5 * s), stone); box((x, y, 1.87 * s), (1.6 * s, 1.6 * s, .18 * s), stone); obj(urn, (x, y, 1.96 * s), scale=s)
    bouquet((x, y, 3.75 * s), .95 * s, K, n, lf, (1.1, 1.1, .85))
    for k in range(9): a = R.uniform(3.4, 6.1); q = [Vector((x + math.cos(a) * d * s, y + math.sin(a) * d * s, (3.5 - z) * s)) for d, z in ((.7, 0), (1.0, .2), (1.1, .7), (1.08, 1.2 + R.random() * .5))]; tube(q, .015, leafm); [put(R.choice([bl, lf, lf, pk]), q[1].lerp(q[3], u), (math.cos(a), math.sin(a), 0), .2 * s) for u in (.1, .3, .5, .7, .9)]
ped(-3.35, -3.6, .95); ped(3.35, -3.6, .95); ped(-2.3, 8.2, .85, 18); ped(2.3, 8.2, .85, 18)
def cypress(x, y, h, r):
    obj(lathe([(.001, h), (r * .45, h * .62), (r * .86, h * .25), (r * .8, .3), (.001, .25)], leafd, 24), (x, y, 0)); pts = []
    for i in range(int(520 * h * r / 4)): u = R.random() ** .75; a = R.random() * 6.283; rr = r * 1.02 * (1 - u) ** .72 * (1 if u > .06 else .85); pts.append(((x + math.cos(a) * rr, y + math.sin(a) * rr, .25 + u * (h - .25)), (math.cos(a) * .7, math.sin(a) * .7, .9)))
    foliage(pts, ld, .34, .35)
for x, y, h, r in ((-6.6, 1.5, 6.4, .95), (6.6, 1.5, 6.4, .95), (-7.9, 4.6, 7.6, 1.05), (7.9, 4.6, 7.6, 1.05), (-5.1, 7.4, 5.6, .8), (5.1, 7.4, 5.6, .8)): cypress(x, y, h, r)
for x, y, r in ((-4.7, 1.2, .85), (4.7, 1.2, .85), (-5.6, -1.4, .7), (5.6, -1.4, .7), (-3.3, 3.6, .6), (3.3, 3.6, .6)): obj(ball(r * .95, leafd), (x, y, r * .85)); foliage(sph((x, y, r * .85), r, int(420 * r), zmin=-.6), ld, .22, .5)
for x, y, r, n in ((-3.0, -7.6, .85, 22), (3.1, -7.8, .85, 22), (-1.9, -8.4, .5, 9), (2.0, -8.6, .5, 9)): bouquet((x, y, .2), r, K, n, lf, (1.25, 1, .85), -.1, .4)
# the pavilion beyond, faded by morning haze
def dome(x, y, z, r, m): obj(lathe([(r, 0), (r * 1.06, .06 * r), (r * 1.16, .4 * r), (r * 1.0, .85 * r), (r * .55, 1.25 * r), (r * .16, 1.5 * r), (.05 * r, 1.65 * r), (.09 * r, 1.74 * r), (.03 * r, 1.84 * r), (.001, 2.1 * r)], m, 48), (x, y, z))
yb = 26
for x, w, h, r in ((0, 5.4, 6.2, 2.2), (-5.6, 3.2, 4.6, 1.2), (5.6, 3.2, 4.6, 1.2), (-9.6, 3, 3.6, 1), (9.6, 3, 3.6, 1)):
    box((x, yb + 2, h + .2), (w * 1.12, 3.4, .4), far); dome(x, yb + 2, h + .4, r, far); n = 4 if w > 4 else 3
    for i in range(n): box((x - w / 2 + w * i / (n - 1), yb + .4, h / 2), (.32, .32, h), far)
    box((x, yb + 3.8, h / 2), (w, .2, h), far2)
    for sx in (-1, 1): dome(x + sx * w * .5, yb + 1, h + .4, r * .3, far)
hz = mat('haze', '#FCE6DA', 1., emit=.35); t = hz.node_tree; uv = t.nodes.new('ShaderNodeUVMap'); sp = t.nodes.new('ShaderNodeSeparateXYZ'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = .5; mr.inputs[4].default_value = 0; mr.interpolation_type = 'SMOOTHSTEP'
t.links.new(uv.outputs[0], sp.inputs[0]); t.links.new(sp.outputs['Y'], mr.inputs[0]); t.links.new(mr.outputs[0], t.nodes['Principled BSDF'].inputs['Alpha'])
for y in (15, 23, 34): obj(grid(1, 1, lambda u, w: ((w - .5) * 120, 0, -1 + u * 12), hz, 'hz'), (0, y, 0))
for k, (y, c, h) in enumerate(((42, '#EFCFC6', 7), (55, '#F4D9CF', 11))): 
    v = []; [v.extend([(x, y, -1), (x, y, h * (.55 + .28 * math.sin(x * .09 + k * 2) + .12 * math.sin(x * .23 + k)))]) for x in range(-70, 71, 2)]; obj(mesh('h', v, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(70)], mat('hill%d' % k, c, 1.)))
pt = petal_mesh(.2, .1, .3, .3, mat('pt', '#F3AEB8', .5, sss=.3, vary=.15))
for i in range(150): a, d = R.random() * 6.283, R.uniform(3.2, 9); obj(pt, (math.cos(a) * d, math.sin(a) * d - 2, .03), (R.uniform(-.3, .3), R.uniform(-.3, .3), R.random() * 6.28), R.uniform(.7, 1.3))
render('garden')
