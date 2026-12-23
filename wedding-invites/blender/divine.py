"""Direction 2, the sunrise darshan. Three layers so the camera can move through them:
   python divine.py hills|frame|altar"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit3d import *
from mathutils import noise
what = sys.argv[1]; lay = 'dv_' + what
def flame(p, s):
    a = R.random() * 6
    for w, h in ((1, 1), (.5, .62)): obj(grid(40, 32, lambda u, v: ((.17 * w * math.sin(math.pi * u ** .52) ** .9 * (1 - .25 * u)) * math.cos(6.2832 * v) + .05 * math.sin(a + u * 5) * u * u, (.17 * w * math.sin(math.pi * u ** .52) ** .9 * (1 - .25 * u)) * math.sin(6.2832 * v), u * .85 * h), flame_mat(), 'flame'), p, scale=s)
def kinds(): return [rose('#F2A9B6', '#CF6079', 1, 6, 'd1'), rose('#FDEFE6', '#F0C6B4', 1, 6, 'd2'), blossom('#FFF3EF', '#F0AEBB', 1, 5, 'd3', rows=2), blossom('#EE9DB0', '#C4506F', 1, 7, 'd4', rows=2)]
if what == 'hills':
    reset(1080, 2340, 40, False); persp((0, 0, 9), (0, 60, 10.5), 34); world('#F3C79A', 1.0, '#C9BDB4')
    light('SUN', (12, 100, 22), 3.2, col='#FFC98A', angle=.03); light('SUN', (-10, -20, 30), .5, col='#CFC3C8', angle=.8)
    sky = bpy.data.materials.new('sky'); sky.use_nodes = True; t = sky.node_tree; t.nodes.clear(); N, L = t.nodes.new, t.links.new
    uv = N('ShaderNodeUVMap'); sp = N('ShaderNodeSeparateXYZ'); rp = N('ShaderNodeValToRGB'); em = N('ShaderNodeEmission'); o = N('ShaderNodeOutputMaterial'); L(uv.outputs[0], sp.inputs[0]); L(sp.outputs['Y'], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].color = (*lin('#FFE3AE'), 1); e[1].color = (*lin('#8D8C93'), 1)
    for p, c in ((.10, '#FBCB8C'), (.26, '#EDB08A'), (.5, '#C7A095')): x = e.new(p); x.color = (*lin(c), 1)
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (5, 26, 1); ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 1.; ns.inputs['Detail'].default_value = 9; ns.inputs['Roughness'].default_value = .62; ns.inputs['Distortion'].default_value = .6
    cr = N('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .5; cr.color_ramp.elements[1].position = .74; cr.color_ramp.elements[0].color = (0, 0, 0, 1); cr.color_ramp.elements[1].color = (.7, .7, .7, 1); mx = N('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (*lin('#FFE2C4'), 1)
    L(uv.outputs[0], mp.inputs[0]); L(mp.outputs[0], ns.inputs['Vector']); L(ns.outputs[0], cr.inputs[0]); L(cr.outputs[0], mx.inputs[0]); L(rp.outputs[0], mx.inputs[6]); L(mx.outputs[2], em.inputs[0]); L(em.outputs[0], o.inputs[0])
    obj(grid(1, 1, lambda u, w: ((w - .5) * 700, 420, 2 + u * 330), sky, 'sky'))
    glow = bpy.data.materials.new('glow'); glow.use_nodes = True; t = glow.node_tree; t.nodes.clear(); N, L = t.nodes.new, t.links.new; tc = N('ShaderNodeTexCoord'); ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; r = N('ShaderNodeValToRGB'); em = N('ShaderNodeEmission'); em.inputs[0].default_value = (*lin('#FFE9BE'), 1); em.inputs[1].default_value = 1.5; tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial')
    L(tc.outputs['Object'], ln.inputs[0]); L(ln.outputs['Value'], r.inputs[0]); q = r.color_ramp.elements; q[0].color = (1, 1, 1, 1); q[0].position = .05; q[1].color = (0, 0, 0, 1); x = q.new(.09); x.color = (.5, .5, .5, 1); x = q.new(.3); x.color = (.14, .14, .14, 1); L(r.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0])
    obj(mesh('glow', [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], glow, smooth=False), (20, 400, 62), scale=95)
    cols = ['#7C8C58', '#7F8E5E', '#8E966C', '#A59F7E', '#C2AD8C', '#DFC09A']; hz = mat('mist', '#FBDDB6', 1., emit=.5); t = hz.node_tree; uv = t.nodes.new('ShaderNodeUVMap'); s = t.nodes.new('ShaderNodeSeparateXYZ'); m = t.nodes.new('ShaderNodeMapRange'); m.interpolation_type = 'SMOOTHSTEP'; m.inputs[3].default_value = .72; m.inputs[4].default_value = 0; t.links.new(uv.outputs[0], s.inputs[0]); t.links.new(s.outputs['Y'], m.inputs[0]); t.links.new(m.outputs[0], t.nodes['Principled BSDF'].inputs['Alpha'])
    leaf = leaf_mesh(1, .34, mat('tl', '#5C6A3C', .7, sss=.2, vary=.4)); lt = [ball(1, mat('tb', '#465633', .9, bump=1.5, bscale=9))]
    clump = []
    for k in range(4):
        V, F = [], []; q = random.Random(k)
        for i in range(620):
            v = Vector((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))).normalized(); b = Vector((q.uniform(-.55, .55), q.uniform(-.55, .55), q.uniform(-.25, .5))); p = b + v * .6; a = v.cross(Vector((q.random(), q.random(), q.random()))).normalized() * .085; c = v.cross(a).normalized() * .05 + v * .03; n = len(V); V += [p - a, p + c, p + a, p - c]; F.append((n, n + 1, n + 2, n + 3))
        clump.append(mesh('cl%d' % k, V, F, mat('fol', '#7F9150', .8, sss=.15, vary=.45)))
    for k, (y0, h, f) in enumerate(((16, 4.2, .06), (40, 9, .042), (78, 19, .028), (130, 32, .019), (200, 47, .013), (300, 66, .010))):
        def z(x, y, k=k, h=h, f=f): return h * (.5 + .85 * (1 - abs(noise.noise(Vector((x * f * .8 + k * 3.1, k * 7.3, y * f * .7)))) * 1.9) * .62 + .3 * noise.noise(Vector((x * f, k * 7.3, y * f))) - .3) + h * .12 * noise.noise(Vector((x * f * 5, y * f * 5, k))) - 1.5 + .018 * abs(x) * (k < 3)
        W, D = 30 + y0 * 1.3, 12 + y0 * .16; prof = lambda u: math.sin(math.pi * min(1, u * 1.0 + .06) ** .8) if u < 1 else 0
        obj(grid(26, 130, lambda u, w: ((w - .5) * W * 2, y0 + u * D, z((w - .5) * W * 2, y0 + u * D) * (.25 + .75 * math.sin(math.pi * (.1 + .8 * u)))), mat('hl%d' % k, cols[k], .95, bump=.6, bscale=2), 'hill'))
        for i in range((230, 330, 420, 300, 0, 0)[k]):
            u, x = R.random(), R.uniform(-1, 1) * W * (.55 if k < 2 else .6); y = y0 + u * D
            if noise.noise(Vector((x * .11, y * .09, k * 3))) < -.02: continue
            r = R.uniform(.5, 1.15) * (1, 1.15, 1.35, 1.8)[k]; obj(R.choice(clump), (x, y, z(x, y) * (.25 + .75 * math.sin(math.pi * (.1 + .8 * u))) + r * .45), (0, 0, R.random() * 6), r)
        if k: obj(grid(1, 1, lambda u, w: ((w - .5) * 700, y0 - 3, -2 + u * (h * .55 + 5)), hz, 'mist'))
elif what == 'frame':
    reset(1080, 2340, 56, True); ortho(10.8); world('#FFE9DC', .7); light('SUN', (-5, 7, 8), 2.5, col='#FFEBD2', angle=.25); light('SUN', (7, 2, 4), .8, col='#FFC9A0', angle=.4); K = kinds(); g = mat('brass', '#E0A850', .25, 1., bump=.06, bscale=14); st = mat('sand', '#F0D3AE', .7, bump=.3, bscale=8); silk = mat('rosesilk', '#EBA0AB', .42, sheen=.7, bump=.04, bscale=30); lf = leaf_mesh(1, .28, mat('leaf', '#7C9563', .55, sss=.15, vary=.3))
    for sx in (-1, 1):
        def dr(u, w, sx=sx):
            y = 9.6 - 21.4 * u; ga = math.exp(-((u - .515) / .13) ** 2); lo = max(0, (u - .515) / .485); wide = 4.95 * (1 - u / .515) ** .75 if u < .515 else 0; wd = max(.62, wide) + 1.25 * lo ** .7; x = 5.75 - wd * (1 - w); ph = w * 46 + 1.6 * math.sin(u * 2.2) + math.sin(w * 9) * .8
            return (sx * x, y - .5 * (1 - w) * 0, (.26 * (1 - .5 * ga)) * math.sin(ph) + .08 * math.sin(ph * 2.3 + u * 7) + .35 * (1 - w))
        obj(grid(170, 260, dr, silk, 'drape')); tube([Vector(dr(i / 90, .004)) + Vector((0, 0, .05)) for i in range(91)], .05, g)
        tube([(sx * 5.6, -1.15, .3), (sx * 5.3, -1.45, .75), (sx * 5.0, -1.5, .8), (sx * 4.75, -1.3, .55)], .12, g); put(K[0], (sx * 5.0, -1.45, 1.0), (0, 0, 1), .62); put(K[1], (sx * 4.55, -1.15, .9), (0, 0, 1), .42); put(K[3], (sx * 5.2, -2.1, .9), (0, 0, 1), .38)
        for j, (x, y, r) in enumerate(((5.0, -9.9, 1.05), (3.9, -10.9, .8), (5.1, -8.4, .7), (4.2, -9.0, .62), (2.8, -11.2, .6), (3.2, -9.9, .5), (4.6, -11.2, 1.0), (4.6, -7.7, .42), (2.2, -11.5, .4))):
            for i in range(9): put(lf, (sx * x + R.uniform(-.6, .6) * r, y + R.uniform(-.2, .8) * r, .1), (R.uniform(-1, 1), R.uniform(-.2, 1), .7), r * 1.1)
            put(K[j % 4], (sx * x, y, .5 + .2 * j), (0, .15, 1), r)
    top = lambda x: 10.15 - .5 * math.cos(x * 1.3)
    for i in range(320): x = R.uniform(-5.7, 5.7); put(lf, (x, top(x) + R.uniform(-1.2, 1.0), .6), (R.uniform(-.6, .6), R.uniform(-1, .2), 1), R.uniform(.5, 1.0))
    pts = []
    for i in range(6000):
        x = R.uniform(-5.8, 5.8); y = top(x) + R.uniform(-.85, 1.7); r = R.choice((.6, .5, .38, .3))
        if all((x - a) ** 2 + (y - b) ** 2 > (.74 * (r + c)) ** 2 for a, b, c in pts): pts.append((x, y, r)); put(K[0 if r > .55 else R.randrange(4)], (x, y, .8 + r * .5), (R.uniform(-.3, .3), R.uniform(-.4, .1), 1), r)
    for i in range(21):
        x = -5.0 + i * .5; L = 1.0 + 3.0 * abs(x / 5) ** 1.5 + (.7 if i % 2 else 0); y0 = top(x) - .7
        for k in range(int(L / .19)): put(K[2] if k % 6 else K[3], (x + .02 * math.sin(k), y0 - k * .19, .75), (R.uniform(-.5, .5), R.uniform(-.4, .4), 1), .11 if k % 6 else .15)
        if i % 4 == 2: o = obj(bell_mesh(g), (x, y0 - L - .9, .8), (-math.pi / 2, 0, 0), .55)
        else: put(K[0], (x, y0 - L - .08, .8), (0, -.3, 1), .22)
elif what == 'altar':
    reset(1080, 1100, 56, True); persp((0, -15, 3.4), (0, 0, 2.6), 50); world('#F6D2B4', .6); light('SUN', (5, 12, 5), 2.6, col='#FFC68C', angle=.1); light('AREA', (-6, -8, 8), 650, 6, '#FFE6DA', (0, 0, 1)); K = kinds(); g = mat('brass', '#E0A850', .24, 1., bump=.06, bscale=14); mb = mat('marble', '#F3CFC6', .35, coat=.25, bump=.1, bscale=3); lf = leaf_mesh(1, .28, mat('leaf', '#6F8B57', .55, sss=.15, vary=.3))
    for z, d, h in ((-.35, 5.2, .7), (-1.05, 6.6, .7), (-1.75, 8.0, .7)):
        o = obj(mesh('st', [(sx * 16, sy * d / 2 - (.0), sz * h / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], mb, smooth=False), (0, 0, z)); b = o.modifiers.new('b', 'BEVEL'); b.width = .06; b.segments = 3
    # trishul: shaft, three blades, damru tied with red cloth
    X = 0; tube([(X, .3, 0), (X, .3, 3), (X, .3, 5.6)], .085, g)
    for z in (.4, 2.2, 4.6, 5.5): obj(lathe([(.09, -.12), (.17, -.06), (.19, 0), (.17, .06), (.09, .12)], g, 32), (X, .3, z))
    obj(lathe([(.14, 0), (.2, .1), (.12, .22), (.08, .5), (.11, .8), (.16, 1.2), (.12, 1.6), (.001, 2.15)], g, 32, sm=5), (X, .3, 5.6), scale=(1, .5, 1))
    for sx in (-1, 1):
        P = smooth([(.05, 5.75), (.5, 5.8), (.86, 6.15), (.86, 6.7), (.70, 7.2), (.98, 7.5)], 8); n = len(P); c = bpy.data.curves.new('bl', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = .1; c.bevel_resolution = 6; s = c.splines.new('POLY'); s.points.add(n - 1)
        for i, (q, p) in enumerate(zip(s.points, P)): q.co = (X + sx * p[0], .3, p[1], 1); q.radius = (1 + .5 * math.sin(i / n * 3.1)) * (1 - max(0, (i / n - .7) / .3) ** 2 * .97)
        c.materials.append(g); o = bpy.data.objects.new('bl', c); bpy.context.collection.objects.link(o)
    dm = lathe([(.001, -.42), (.34, -.42), (.36, -.38), (.3, -.25), (.1, 0), (.3, .25), (.36, .38), (.34, .42), (.001, .42)], mat('dam', '#8E3B22', .45, coat=.4), 48, sm=3); obj(dm, (X + .1, .08, 4.75), (0, math.pi / 2, .1), .95); [obj(lathe([(.345, -.03), (.385, 0), (.345, .03)], g, 40), (X + .1 + s * .37, .08, 4.75), (0, math.pi / 2, .1), .95) for s in (-1, 1)]
    red = mat('redcloth', '#C2203A', .5, sheen=.7)
    for ph, dx, L in ((0, .5, 1.9), (2, .85, 1.5), (4, -.35, 1.7)): obj(grid(50, 12, lambda u, w: (X + dx * u + .12 * math.sin(u * 6 + ph) + (w - .5) * (.12 + .42 * u), .1 - .12 * math.sin(u * 9 + ph + w * 2) * u, 4.45 - L * u + .06 * math.sin(w * 8 + u * 5) * u), red, 'cl'))
    tube([(X + .16 * math.cos(a), .3 + .16 * math.sin(a), 4.45) for a in (6.283 * i / 40 for i in range(40))], .07, red, True)
    ru = ball(.085, mat('rud', '#6B3420', .8, bump=1.4, bscale=30), 20)
    for i in range(46): a = 6.283 * i / 46; obj(ru, (X + .42 * math.sin(a), .02 - .1 * math.cos(a), 3.4 + .85 * math.cos(a)))
    D = lathe([(.001, 0), (.2, 0), (.22, .05), (.42, .2), (.55, .36), (.52, .38), (.38, .26), (.001, .2)], g, 48)
    for x, y, s in ((-1.7, -1.5, 1.0), (1.7, -1.5, 1.0), (-2.9, -1.0, .8), (2.9, -1.0, .8), (-.75, -1.9, .72), (.75, -1.9, .72)): obj(D, (x, y, 0), scale=s); flame((x, y, .3 * s), 1.1 * s)
    for x, y, r, n in ((0, -.3, .62, 16), (-1.0, -.4, .42, 9), (1.0, -.4, .42, 9)): bouquet((x, y, .1), r, K, n, lf, (1.3, 1, .7), -.05, .42)
    pt = petal_mesh(.24, .12, .3, .3, mat('pt', '#EC9AAA', .5, sss=.3, vary=.2))
    for i in range(170): y = R.uniform(-3.9, 1.8); z = 0 if y > -2.6 else (-.7 if y > -3.3 else -1.4); obj(pt, (R.uniform(-5, 5), y, z + .04), (R.uniform(-.4, .4), R.uniform(-.4, .4), R.random() * 6.28), R.uniform(.7, 1.3))
render(lay)
