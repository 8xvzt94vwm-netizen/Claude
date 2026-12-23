"""Ceremony objects, each on a transparent ground: python emblems.py kalash|havan|mandap|plaque|bells|garland|corner|lantern|diya"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3d import *
what = sys.argv[1]
def studio(w, h, loc, tgt, lens, sm=64):
    s = reset(w, h, sm, True); persp(loc, tgt, lens); world('#FFF0E2', .85, '#FFFFFF'); light('AREA', (-6, -5, 8), 620, 4, '#FFF0DC', tgt); light('AREA', (6, -3, 4), 170, 4, '#FFDCE0', tgt); light('AREA', (0, 6, 6), 260, 3, '#FFE9C8', tgt)
def pal():
    g = dict(brass=mat('brass', '#E3AE55', .24, 1., bump=.08, bscale=14), red=mat('red', '#B4232F', .5, sheen=.5), leaf=mat('leaf', '#6F9558', .5, sss=.15, vary=.25), coco=mat('coco', '#8A5A35', .9, bump=1.2, bscale=26), white=mat('pearl', '#FFF8EE', .25, coat=.5), wood=mat('wood', '#7A4A2E', .7, bump=.6, bscale=8), brick=mat('brick', '#C77A56', .85, bump=.6, bscale=12))
    g.update(K=[rose('#F4B0BA', '#D8707F', 1, 6, 'r1'), rose('#FDF1E6', '#F3D2BC', 1, 6, 'r2'), marigold(), marigold('#FFC63A', '#E88A10', 1, 'm2'), blossom('#FFF4F0', '#F2B4BE', 1, 5, 'b1', rows=2)], lf=leaf_mesh(1, .26, g['leaf'], .1, .1)); return g
def flame(p, s, core='#FFF0B0'):
    a, b = R.random() * 6, R.uniform(.7, 1.3)
    for w, h in ((1, 1), (.5, .62)):
        def f(u, v, w=w, h=h): r = .17 * w * math.sin(math.pi * u ** .52) ** .9 * (1 - .25 * u); t = 6.2832 * v; k = u * u; return (r * math.cos(t) + .07 * math.sin(a + u * 5 * b) * k, r * math.sin(t), u * .85 * h)
        obj(grid(40, 32, f, flame_mat(), 'flame'), p, scale=s)
def string(p, q, sag, me, step, s, alt=None):
    p, q = Vector(p), Vector(q); n = max(3, int((q - p).length * 1.15 / step))
    for i in range(n + 1): u = i / n; put(alt if alt and i % 4 == 0 else me, p.lerp(q, u) - Vector((0, 0, sag * 4 * u * (1 - u))), (R.uniform(-.7, .7), -1, R.uniform(-.4, .5)), s)
DIYA = [(.001, 0), (.2, 0), (.22, .05), (.42, .2), (.55, .36), (.52, .38), (.38, .26), (.001, .2)]
if what == 'kalash':
    studio(900, 900, (0, -9, 2.7), (0, 0, 1.6), 55); g = pal(); b = g['brass']
    obj(lathe([(.001, 0), (.62, 0), (.64, .08), (.5, .14), (.46, .22), (.78, .42), (1.1, .8), (1.16, 1.1), (1.02, 1.42), (.66, 1.66), (.56, 1.74), (.55, 1.9), (.74, 2.02), (.76, 2.08), (.6, 2.08), (.5, 1.9), (.001, 1.85)], b, 96, sm=6))
    for z, r in ((.82, 1.12), (1.36, 1.07)): tube([(math.cos(a) * r, math.sin(a) * r, z) for a in (6.283 * i / 60 for i in range(60))], .025, b, True)
    red = g['red']; tube([(math.cos(a) * .59, math.sin(a) * .59, 1.8 + .03 * math.sin(a * 5)) for a in (6.283 * i / 60 for i in range(60))], .06, red, True)
    for a in (-1.9, -1.57, -1.24): obj(lathe([(.001, 0), (.055, .0), (.001, .02)], red, 20), mx=Matrix.Translation((math.cos(a) * 1.155, math.sin(a) * 1.155, 1.08)) @ face((math.cos(a), math.sin(a), 0)))
    ml = leaf_mesh(1.25, .27, g['leaf'], .06, -.38, 'mango')
    for i in range(9): a = 6.283 * i / 9 + .17; obj(ml, mx=Matrix.Translation((math.cos(a) * .36, math.sin(a) * .36, 1.98)) @ Matrix.Rotation(a - math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.radians(52), 4, 'X'))
    obj(lathe([(.001, -.5), (.34, -.4), (.55, 0), (.5, .32), (.28, .62), (.1, .82), (.001, .95)], g['coco'], 48, sm=6), (0, 0, 2.55))
    for i in range(26): a = R.random() * 6.28; tube([(math.cos(a) * .12, math.sin(a) * .12, 3.2), (math.cos(a) * .1, math.sin(a) * .1, 3.5), (math.cos(a) * .22, math.sin(a) * .22, 3.72)], .016, g['coco'])
    for i in range(17): a = math.pi + math.pi * (i + .5) / 17; z = 1.62 - .62 * math.sin((i + .5) / 17 * math.pi); q = .8 + (1.62 - z) * .62; put(g['K'][2 if i % 4 else 4], (math.cos(a) * q, math.sin(a) * q, z), (math.cos(a), math.sin(a), .2), .15)
    for x in (-1.95, 1.95): obj(lathe(DIYA, b, 48), (x, -.7, 0)); flame((x, -.72, .3), 1.05)
    for (x, y, s, k) in ((-1.25, -1.1, .36, 0), (-.8, -1.35, .3, 1), (1.25, -1.1, .36, 2), (.82, -1.35, .28, 0), (-1.55, -.2, .32, 3), (1.55, -.2, .34, 1), (0, -1.5, .26, 4), (.4, -1.45, .22, 3), (-.38, -1.48, .24, 2)): put(g['K'][k], (x, y, .16), (x * .3, -.8, .9), s)
    for i in range(22): a = R.uniform(3.3, 6.1); obj(g['lf'], (math.cos(a) * 1.5, math.sin(a) * 1.0 - .2, .05), (.25, 0, a - 1.57 + R.uniform(-.5, .5)), .5)
elif what == 'havan':
    studio(900, 900, (0, -9.4, 4.1), (0, 0, 1.15), 53); g = pal(); br = g['brick']
    def box(c, d, m, bev=.03):
        x, y, z = (v / 2 for v in d); o = obj(mesh('b', [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, smooth=False), c); b = o.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 2
    for k, (w, z) in enumerate(((3.7, .16), (3.0, .48), (2.35, .8))):
        for sx, sy in ((0, -1), (0, 1), (1, 0), (-1, 0)): box((sx * w / 2, sy * w / 2, z), (w + .32 if sx == 0 else .32, w - .32 if sy == 0 else .32, .31), (br, g['brass'], br)[k])
    box((0, 0, .4), (3.2, 3.2, .2), g['wood'])
    for i in range(14): a = i * 2.4; tube([(math.cos(a) * .85, math.sin(a) * .85, .75 + .06 * i % .3), (-math.cos(a) * .6, -math.sin(a) * .6, 1.05 + .02 * i)], .09, g['wood'])
    for x, y, s in ((0, 0, 3.0), (-.38, -.15, 2.1), (.4, -.1, 2.2), (.12, -.4, 1.7), (-.2, .3, 2.3), (.62, .2, 1.4), (-.65, .15, 1.4)): flame((x, y, .85), s)
    light('POINT', (0, 0, 2.0), 160, .5, '#FF9A3D')
    for a in range(4):
        for i in range(8): t = -1.55 + i * .443; x, y = ((t, -1.98), (1.98, t), (t, 1.98), (-1.98, t))[a]; put(g['K'][(i + a) % 5], (x, y, .42), (x * .3, y * .3 - .2, 1), .23)
    for x in (-2.75, 2.75): obj(lathe(DIYA, g['brass'], 48), (x, -.9, 0), scale=1.1); flame((x, -.92, .33), 1.15)
elif what == 'mandap':
    studio(1000, 900, (0, -17, 3.3), (0, 0, 3.25), 60); g = pal(); iv = mat('ivs', '#FBF0E2', .6, bump=.2, bscale=10); silk = mat('silkp', '#F3BFC3', .45, sheen=.7)
    obj(lathe([(.001, 0), (3.6, 0), (3.6, .18), (3.3, .2), (3.3, .4), (.001, .4)], iv, 96))
    cols = [(-2.3, -1.3), (2.3, -1.3), (-2.0, 1.4), (2.0, 1.4)]
    for x, y in cols: obj(lathe([(.3, .4), (.3, .6), (.2, .7), (.17, 1.2), (.19, 2.6), (.16, 4.1), (.28, 4.3), (.3, 4.5)], iv, 40), (x, y, 0)); tube([(x + .2 * math.cos(t * .9), y + .2 * math.sin(t * .9), .8 + t * .17) for t in range(20)], .03, g['brass'])
    obj(lathe([(2.95, 4.4), (3.0, 4.6), (2.75, 4.72), (2.7, 4.8), (2.72, 5.05), (2.3, 5.6), (1.35, 6.05), (.5, 6.35), (.16, 6.6), (.12, 6.8), (.18, 6.95), (.04, 7.2), (.001, 7.5)], iv, 96, sm=5)); obj(lathe([(2.99, 4.42), (3.06, 4.5), (3.02, 4.62)], g['brass'], 96))
    rb = [(r + .025, z + .02) for r, z in smooth([(2.72, 5.05), (2.3, 5.6), (1.35, 6.05), (.5, 6.35), (.16, 6.6)], 6)]
    for i in range(16): a = 6.283 * i / 16; tube([(math.cos(a) * r, math.sin(a) * r, z) for r, z in rb], .024, g['brass'])
    n = 84
    for i in range(n): a = 6.283 * i / n; put(g['K'][i % 5], (math.cos(a) * 3.0, math.sin(a) * 3.0, 4.5 + R.uniform(-.12, .16)), (math.cos(a), math.sin(a), .1), .27)
    for i in range(22): a = math.pi + math.pi * (i + .5) / 22; L = 1.0 + .7 * abs(math.cos(a)) ** 2 + .18 * (i % 2); [put(g['K'][(1, 2, 4, 3)[(i + k // 3) % 4] if k * .15 < L - .15 else 0], (math.cos(a) * 2.95, math.sin(a) * 2.95, 4.25 - k * .15), (R.uniform(-.5, .5), -1, 0), .1 if k * .15 < L - .15 else .16) for k in range(int(L / .15) + 1)]
    for sx in (-1, 1):
        def dr(u, w, sx=sx): y = 4.35 - 3.9 * u; ga = math.exp(-((u - .55) / .22) ** 2); wd = .95 * (1 - .62 * ga) + .1 * u; return (sx * (2.5 - wd * (1 - w) + .1 * ga), -1.45 + .13 * math.sin(w * 30 + u * 3) * (1 - .4 * ga), y)
        obj(grid(60, 90, dr, silk)); obj(lathe([(.001, 0), (.34, 0)], g['brass'], 4), (0, 0, -9)); put(g['K'][0], (sx * 2.35, -1.68, 2.2), (0, -1, .1), .3); put(g['K'][1], (sx * 2.12, -1.66, 2.05), (0, -1, 0), .22); put(g['K'][2], (sx * 2.5, -1.62, 1.98), (0, -1, 0), .2)
    for x in (-.75, .75):
        obj(lathe([(.001, .4), (.42, .4), (.45, .5), (.4, .9), (.5, 1.0), (.5, 1.1), (.001, 1.12)], silk, 40), (x, .4, 0)); obj(lathe([(.42, .48), (.46, .52), (.42, .56)], g['brass'], 40), (x, .4, 0))
    for sx, sy in ((0, -1), (0, 1), (1, 0), (-1, 0)): pass
    obj(lathe([(.001, .4), (.5, .4), (.5, .5), (.38, .54), (.42, .72), (.001, .7)], g['brass'], 4), (0, -.9, 0), (0, 0, .785)); [flame((x, -.9, .7), s) for x, s in ((0, 1.1), (-.13, .75), (.13, .8))]; light('POINT', (0, -1.1, 1.4), 40, .3, '#FFA24A')
    for x, y, r, n in ((-2.7, -2.1, .55, 15), (2.7, -2.1, .55, 15), (-3.25, -1.2, .4, 9), (3.25, -1.2, .4, 9)): bouquet((x, y, .3), r, g['K'], n, g['lf'], (1.1, 1, .9), -.1, .42)
elif what == 'bells':
    for k, (n, L) in enumerate((('bell_a', 5.2), ('bell_b', 3.6))):
        studio(300, 1100, (0, -30, -L / 2), (0, 0, -4.1), 105); g = pal(); b = g['brass']
        for i in range(int(L / .17)): tube([((math.cos(a) * .062, 0, math.sin(a) * .115 - i * .17) if i % 2 else (math.sin(a) * 0 + math.cos(a) * .02, math.cos(a) * .06, math.sin(a) * .115 - i * .17)) for a in (6.283 * j / 16 for j in range(16))], .022, b, True)
        obj(bell_mesh(b), (0, 0, -L - 1.05)); obj(ball(.13, b), (0, 0, -L - 1.15))
        for z, r in ((-L - .75, .5), (-L - .38, .44)): tube([(math.cos(a) * r, math.sin(a) * r, z) for a in (6.283 * i / 40 for i in range(40))], .018, b, True)
        for i in range(9): put(g['K'][(i * 2) % 5], (R.uniform(-.24, .24), -.2 + R.uniform(-.1, .1), -L - .02 + R.uniform(-.1, .22)), (R.uniform(-.6, .6), -1, .4), .19)
        for i in range(8): put(g['lf'], (R.uniform(-.2, .2), -.05, -L + .05), (R.uniform(-1, 1), -.6, R.uniform(-.5, 1)), .4)
        render(n)
    sys.exit()
elif what == 'garland':
    reset(1080, 620, 64, True); ortho(10.8); world('#FFF3E8', .75); light('SUN', (-6, 7, 8), 2.6, col='#FFF2DF', angle=.3); g = pal(); rr = [rose('#F6C2C8', '#E08C99', 1, 6, 'g1'), rose('#FFF6EE', '#F5DBC9', 1, 6, 'g2'), blossom('#FFF6F2', '#F4BEC7', 1, 5, 'g3', rows=2), blossom('#F2A9B7', '#CF5C78', 1, 7, 'g4', rows=2)]
    top = lambda x: 2.75 - .95 * math.exp(-((abs(x) - 5.2) / 1.5) ** 2) - .12 * math.cos(x * 2.2)
    for i in range(230): x = R.uniform(-5.7, 5.7); put(g['lf'], (x, top(x) + R.uniform(-.75, .5), R.uniform(-.4, 0)), (R.uniform(-.5, .5), R.uniform(-.9, .1), 1), R.uniform(.5, .95))
    pts = []
    for i in range(4000):
        x = R.uniform(-5.8, 5.8); y = top(x) + R.uniform(-.5, .75); r = R.choice((.52, .42, .34, .26))
        if all((x - a) ** 2 + (y - b) ** 2 > (.74 * (r + c)) ** 2 for a, b, c in pts): pts.append((x, y, r)); put(rr[0 if r > .5 else R.randrange(4)], (x, y, .2 + r * .5), (R.uniform(-.3, .3), R.uniform(-.45, .1), 1), r)
    for i in range(27):
        x = -5.2 + i * .4 + R.uniform(-.06, .06); L = .7 + 2.4 * abs(x / 5.2) ** 1.6 + (.35 if i % 2 else 0); y0 = top(x) - .4; k = 0
        while k * .17 < L: put(rr[2] if k % 5 else rr[3], (x + .02 * math.sin(k), y0 - k * .17, .05), (R.uniform(-.5, .5), R.uniform(-.4, .4), 1), .095 if k % 5 else .13); k += 1
        put(rr[0 if i % 2 else 3], (x, y0 - L - .08, .1), (0, -.3, 1), .2)
elif what == 'corner':
    reset(700, 700, 64, True); ortho(7); world('#FFF3E8', .75); light('SUN', (-6, 7, 8), 2.6, col='#FFF2DF', angle=.3); g = pal(); rr = [rose('#F6C2C8', '#E08C99', 1, 7, 'g1'), rose('#FFF6EE', '#F5DBC9', 1, 7, 'g2'), blossom('#FFF6F2', '#F4BEC7', 1, 5, 'g3', rows=2), blossom('#F2A9B7', '#CF5C78', 1, 7, 'g4', rows=2)]
    for a in range(-22, 113, 9): d = 5.6 - 2.1 * abs(a - 45) / 67 + R.uniform(-.5, .4); th = math.radians(a); [put(g['lf'], (-3.4 + math.cos(th) * d * u, -3.4 + math.sin(th) * d * u, .05), (math.cos(th + s * .8) * .9, math.sin(th + s * .8) * .9, .7), .85 - .35 * u) for u in (.35, .45, .55, .65, .75, .85, .94) for s in (-1, 1)]; tube([(-3.4, -3.4, 0), (-3.4 + math.cos(th) * d * .5, -3.4 + math.sin(th) * d * .5, .1), (-3.4 + math.cos(th) * d, -3.4 + math.sin(th) * d, 0)], .025, g['leaf'], taper=True); a % 2 and put(rr[2], (-3.4 + math.cos(th) * d, -3.4 + math.sin(th) * d, .1), (0, 0, 1), .22)
    for x, y, r, k in ((-1.9, -1.9, 1.35, 0), (-3.0, -.2, .95, 1), (-.2, -3.0, .95, 1), (-.5, -1.4, .62, 3), (-1.6, -.3, .6, 2), (-3.2, 1.1, .55, 3), (1.1, -3.2, .55, 2), (-2.3, .75, .4, 2), (.7, -2.2, .42, 3), (-3.1, -2.7, .9, 3), (-2.4, -3.2, .8, 1)): put(rr[k], (x, y, .5 + r * .3), (.12, .12, 1), r)
elif what == 'plaque':
    reset(760, 560, 80, True); ortho(7.6); world('#F4EEE4', .7); light('SUN', (-7, 8, 7.5), 2.6, col='#FFF4E4', angle=.22); iv = mat('ivory', '#F8F0E3', .8, bump=.2, bscale=40); gd = mat('rose', '#E0B08E', .22, 1.)
    def out(k, n=240):
        q = []
        for i in range(n): a = 6.283 * i / n; r = 1 + .07 * abs(math.sin(a * 4)) ** .6 + .10 * math.exp(-((abs(math.cos(a)) - 1) / .02) ** 2); q.append((3.05 * k * r * math.cos(a), 2.05 * k * r * math.sin(a)))
        return q
    slab(out(1.03), .1, .1, gd, .04); slab(out(1), .26, .16, iv, .05); tube([(x, y, .4) for x, y in out(.9)], .028, gd, True); tube([(x, y, .39) for x, y in out(.85)], .014, gd, True)
    e = leaf_mesh(1, .24, iv, .2, .1); br = blossom('#F8F0E3', '#F8F0E3', 1, 5, 'pb', 'pb', .2, 2); br.materials[0] = br.materials[1] = iv
    for sx in (-1, 1):
        for sy in (-1, 1): [obj(e, (sx * (.35 + i * .2), sy * (1.42 - i * i * .012), .42), (0, 0, -sx * (1.2 if j else 1.9) if sy > 0 else sx * (1.2 if j else 1.9) + math.pi), .34 - i * .025) for i in range(6) for j in (0, 1)]
    for sy in (-1, 1): put(br, (0, sy * 1.42, .48), (0, 0, 1), .3)
elif what == 'ring':
    reset(1000, 1000, 72, True); ortho(20); world('#FFF3E8', .75); light('SUN', (-7, 8, 7.5), 2.6, col='#FFF2E0', angle=.22); g = pal(); b = g['brass']; C = lambda r, z, n=120: [(math.cos(6.283 * i / n) * r, math.sin(6.283 * i / n) * r, z) for i in range(n)]
    tube(C(7.6, .2), .2, b, True); tube(C(6.95, .15), .09, b, True); bd = ball(.13, g['white'], 16); [obj(bd, p) for p in C(7.27, .3, 76)]
    for i in range(28):
        a = 6.283 * i / 28; M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((7.8, 0, .2))
        for s_ in (-1, 1): o = tube([(0, 0, 0), (.55, s_ * .1, .05), (.85, s_ * .5, .05), (.55, s_ * .8, .05), (.3, s_ * .55, .05), (.5, s_ * .42, .05)], .075, b, taper=True); o.matrix_world = M
        obj(bd, mx=M @ Matrix.Translation((1.02, 0, .05)) @ Matrix.Scale(1.2, 4))
    rr = [rose('#F6C2C8', '#E08C99', 1, 7, 'g1'), rose('#FFF6EE', '#F5DBC9', 1, 7, 'g2'), blossom('#FFF6F2', '#F4BEC7', 1, 5, 'g3', rows=2), blossom('#D7C0E6', '#A587C6', 1, 7, 'g4', rows=2)]
    for sy, big in ((1, 1.0), (-1, 1.25)):
        for i in range(34): a = math.pi / 2 * sy + R.uniform(-.55, .55) * big; put(g['lf'], (math.cos(a) * 7.5 + R.uniform(-.4, .4), math.sin(a) * 7.5 + R.uniform(-.6, .6), .5), (math.cos(a) * .5 + R.uniform(-.8, .8), math.sin(a) + R.uniform(-.5, .5), .7), 1.5 * big)
        for d, r_, k in ((0, 1.55, 0), (-.24, 1.15, 1), (.24, 1.15, 3), (-.42, .8, 2), (.42, .8, 2), (-.56, .55, 3), (.56, .55, 0)): a = math.pi / 2 * sy + d * big; put(rr[k], (math.cos(a) * 7.4, math.sin(a) * 7.4, 1), (0, 0, 1), r_ * big)
elif what == 'heart':
    # the ring that frames the scratch foil: matches heart() in invite.js (17 x 16 rem, 1.1 rem margin)
    reset(960, 910, 72, True); ortho(19.2); world('#FFF3E8', .75); light('SUN', (-7, 8, 7.5), 2.6, col='#FFF2E0', angle=.22); g = pal()
    def bz(p0, p1, p2, p3, n=26): return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d for a, b, c, d in zip(p0, p1, p2, p3)) for t in (i / n for i in range(n))]
    q = bz((.5, .97), (.1, .68), (0, .46), (0, .29)) + bz((0, .29), (0, .1), (.13, 0), (.27, 0)) + bz((.27, 0), (.38, 0), (.47, .07), (.5, .17)); q += [(1 - x, y) for x, y in reversed(q[1:])]; q = [((x - .5) * 17, 9.1 - 1.1 - y * 16) for x, y in q]
    tube([(x, y, .2) for x, y in q], .34, g['brass'], True); bd = ball(.17, g['white'], 16); d = 0
    for a, b in zip(q, q[1:]):
        d += math.dist(a, b)
        if d > .42: d = 0; obj(bd, (b[0], b[1], .62))
    rr = [rose('#F6C2C8', '#E08C99', 1, 7, 'g1'), rose('#FFF6EE', '#F5DBC9', 1, 7, 'g2'), blossom('#FFF6F2', '#F4BEC7', 1, 5, 'g3', rows=2)]
    for x, y, r, k in ((0, 5.5, 1.15, 0), (-1.35, 6.2, .8, 1), (1.35, 6.2, .8, 1), (-2.2, 7.0, .5, 2), (2.2, 7.0, .5, 2), (0, 4.4, .5, 2)): put(rr[k], (x, y, .9), (0, 0, 1), r)
    for i in range(14): a = 6.283 * i / 14; put(g['lf'], (math.cos(a) * 1.5, 5.8 + math.sin(a) * .9, .5), (math.cos(a), math.sin(a), .6), 1.3)
elif what == 'lantern':
    studio(420, 1200, (0, -30, -4.2), (0, 0, -4.2), 88); g = pal(); b = g['brass']; w = g['white']; bead = ball(.07, w, 16)
    for i in range(22): obj(bead, (0, 0, -.05 - i * .15))
    obj(lathe([(.001, 0), (.1, 0), (.14, -.1), (.5, -.3), (.95, -.5), (1.0, -.6), (.9, -.62), (.001, -.4)][::-1], b, 64), (0, 0, -3.3))
    for i in range(30): a = 6.283 * i / 30; put(g['K'][(0, 1, 4)[i % 3]], (math.cos(a) * .95, math.sin(a) * .95, -3.88 + R.uniform(-.06, .06)), (math.cos(a), math.sin(a), -.1), .26)
    bouquet((0, 0, -4.35), .62, [g['K'][0], g['K'][1], g['K'][4]], 18, g['lf'], (1, 1, .8), -1, .5)
    for i in range(20):
        a = 6.283 * i / 20; L = 9 + 3 * (i % 2)
        for k in range(L): obj(bead, (math.cos(a) * .93, math.sin(a) * .93, -4.1 - k * .15))
        put(g['K'][0 if i % 2 else 4], (math.cos(a) * .93, math.sin(a) * .93, -4.15 - L * .15), (math.cos(a) * .5, math.sin(a) * .5, -.4), .13)
    for k in range(16): obj(bead, (0, 0, -4.9 - k * .15))
    put(g['K'][0], (0, -.05, -7.4), (0, -1, -.2), .26)
render(what)
