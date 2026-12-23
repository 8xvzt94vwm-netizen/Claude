import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3d import *
# Embossed sage paper doors with a rose-gold seam, 1080 x 2340
SAGE = '#B7C7AE'
s = reset(1080, 2340, 72, False); ortho(10.8); world('#E6EDE2', .62)
light('SUN', (-7, 8, 7.5), 3.1, col='#FFF4E4', angle=.22); light('SUN', (6, -5, 9), .35, col='#DDE8FF', angle=.8)
paper = mat('paper', SAGE, .82, sheen=.15, bump=.22, bscale=45); gold = mat('rose', '#D9A98C', .24, 1., bump=.05, bscale=20); ivory = mat('ivory', '#F3EBDD', .8, bump=.2, bscale=45)
def plane(w, h, z, m): return obj(mesh('pl', [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [(0, 1, 2, 3)], m, smooth=False), (0, 0, z))
plane(14, 26, 0, paper)
def arcpts(cx, cy, r, a0, a1, n=12): return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
def frame(W, H, sc):
    """Rectangle whose corners step in through scallops, the way a jharokha edge does"""
    c = [(W + math.cos(a) * rr, H + math.sin(a) * rr) for a, rr in ((math.pi + math.pi / 2 * k / 48, 2.3 * sc * (1 + .2 * abs(math.sin(math.pi * 3 * k / 48)))) for k in range(49))]
    c = [(x, y) for x, y in c]; q = c + [(x, -y) for x, y in reversed(c)] + [(-x, -y) for x, y in c] + [(-x, y) for x, y in reversed(c)]
    return q
for W, H, sc, r, m in ((4.95, 11.2, .95, .055, gold), (4.72, 10.97, .95, .035, paper), (4.5, 10.75, .95, .09, paper)): tube([(x, y, .02) for x, y in frame(W, H, sc)], r, m, True)
def sprig(x, y, ang, L, n, size, bend=.5, flip=1, berries=False):
    a = ang; p = Vector((x, y, .05)); pts = [p.copy()]; st = L / n
    lm = [leaf_mesh(1, w, paper, .2, .1, 'lf') for w in (.24, .30)]
    for i in range(n):
        a += flip * bend / n; p = p + Vector((math.cos(a), math.sin(a), 0)) * st; pts.append(p.copy()); k = 1 - .5 * i / n
        for sd in (-1, 1):
            th = a + sd * math.radians(R.uniform(40, 58)) - math.pi / 2; o = obj(R.choice(lm), p + Vector((0, 0, .02 + R.random() * .05)), (R.uniform(-.1, .12), sd * R.uniform(.12, .34), th), size * k * R.uniform(.85, 1.12))
        if berries and i % 2: 
            th = a + flip * 1.2; e = p + Vector((math.cos(th), math.sin(th), 0)) * size * .8; tube([p, (p + e) / 2 + Vector((0, 0, .06)), e], .014, paper); obj(ball, e + Vector((0, 0, .07)), scale=.085)
    obj(lm[0], p, (0, 0, a - math.pi / 2), size * .6); tube(pts, .036, paper, taper=True)
ball = lathe([(max(1e-4, math.sin(t * math.pi / 14)), -math.cos(t * math.pi / 14)) for t in range(15)], paper, 24)
rs = rose(SAGE, SAGE, 1, 6, 'emboss', 'em'); rs.materials[0] = paper
bl = blossom(SAGE, SAGE, 1, 5, 'embl', 'em2', cup=.2, rows=2); bl.materials[0] = paper; bl.materials[1] = paper
for f in (-1, 1):
    X = lambda x: x * f; A = lambda d: math.radians(d if f > 0 else 180 - d)
    for (x, y, d, L, n, sz, b) in ((4.3, -10.6, 118, 5.4, 9, 1.25, .5), (3.6, -10.4, 150, 3.2, 6, 1.05, -.3), (4.35, -9.2, 86, 6.2, 10, 1.05, .34), (4.3, -8.9, 128, 3.6, 7, .9, .5), (4.4, 1.7, 116, 4.4, 8, .95, .4), (4.4, 2.4, 82, 4.6, 8, .95, .35), (4.4, 1.2, 160, 2.9, 6, .85, .5), (4.4, -2.6, 118, 2.9, 6, .78, .5), (3.5, 10.0, 232, 3.7, 7, .95, -.4), (3.9, 9.4, 262, 3.4, 7, .95, -.35), (1.2, 10.2, 300, 2.2, 5, .7, .3)):
        sprig(X(x), y, A(d), L, n, sz, b, f, True)
    for (x, y, r, me) in ((3.7, -9.75, 1.0, rs), (2.55, -10.15, .68, bl), (4.15, -8.35, .62, bl), (3.95, 1.75, .74, rs), (4.2, .85, .46, bl), (3.65, 9.55, .82, rs), (2.7, 10.05, .5, bl), (4.2, 8.55, .48, bl)): put(me, (X(x), y, .16 * r), (0, 0, 1), r)
# the seam where the two leaves of the door meet
for x, r in ((-.13, .05), (.13, .05)): tube([(x, -13, .03), (x, 0, .03), (x, 13, .03)], r, gold)
render('doors')
