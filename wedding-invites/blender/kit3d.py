"""Blender (bpy) helpers for the Riya & Udit invite: petals, leaves, silk, brass, embossed paper.
1 unit = 100 px in the flat (orthographic) scenes."""
import bpy, math, random, os
from mathutils import Vector, Matrix, Euler
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'riya-udit', 'img')
R = random.Random(7)

def reset(w, h, samples=64, transparent=True, exposure=0., view='Standard'):
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene
    s.render.engine = 'CYCLES'; c = s.cycles; c.samples = samples; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
    c.max_bounces = 6; c.transparent_max_bounces = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4
    r = s.render; r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = int(os.environ.get('PCT', 100)); r.film_transparent = transparent
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'; r.use_persistent_data = True
    s.view_settings.view_transform = view; s.view_settings.exposure = exposure; mats.clear(); return s
def ortho(w, x=0, y=0):
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); cam.data.type = 'ORTHO'
    s = bpy.context.scene; cam.data.ortho_scale = max(w, w * s.render.resolution_y / s.render.resolution_x); cam.location = (x, y, 30); s.camera = cam; return cam
def persp(loc, target, lens=50, fstop=None, focus=None):
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens; bpy.context.scene.camera = cam
    if fstop: cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    return cam
def world(col, strength=1., top=None):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; n = w.node_tree; b = n.nodes.get('Background') or n.nodes.new('ShaderNodeBackground')
    b.inputs[1].default_value = strength; b.inputs[0].default_value = (*lin(col), 1)
    if top:
        t = n.nodes.new('ShaderNodeTexCoord'); x = n.nodes.new('ShaderNodeSeparateXYZ'); g = n.nodes.new('ShaderNodeMix'); g.data_type = 'RGBA'; m = n.nodes.new('ShaderNodeMapRange')
        n.links.new(t.outputs['Generated'], x.inputs[0]); n.links.new(x.outputs['Z'], m.inputs[0]); m.inputs[1].default_value = -.1; m.inputs[2].default_value = .6
        n.links.new(m.outputs[0], g.inputs[0]); g.inputs[6].default_value = (*lin(col), 1); g.inputs[7].default_value = (*lin(top), 1); n.links.new(g.outputs[2], b.inputs[0])
def light(kind, loc, energy, size=5, col='#ffffff', target=(0, 0, 0), angle=None):
    d = bpy.data.lights.new('l', kind); d.energy = energy; d.color = lin(col)
    if kind == 'AREA': d.size = size
    elif kind == 'SUN': d.angle = angle or .1
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new('l', d); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); return o
def lin(h): h = h.lstrip('#'); return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))

mats = {}
def mat(name, col, rough=.6, metal=0., sss=0., sheen=0., coat=0., bump=0., bscale=60., vary=0., trans=0., emit=0., grad=None, alpha=1.):
    if name in mats: return mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; I = b.inputs; mats[name] = m
    I['Base Color'].default_value = (*lin(col), 1); I['Roughness'].default_value = rough; I['Metallic'].default_value = metal
    I['Subsurface Weight'].default_value = sss; I['Subsurface Radius'].default_value = (.3, .15, .1); I['Subsurface Scale'].default_value = .3
    I['Sheen Weight'].default_value = sheen; I['Coat Weight'].default_value = coat; I['Transmission Weight'].default_value = trans; I['Alpha'].default_value = alpha
    if emit: I['Emission Color'].default_value = (*lin(col), 1); I['Emission Strength'].default_value = emit
    if bump:
        n = t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = bscale; n.inputs['Detail'].default_value = 8; bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = .02
        c = t.nodes.new('ShaderNodeTexCoord'); t.links.new(c.outputs['Object'], n.inputs['Vector']); t.links.new(n.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], I['Normal'])
    last = None
    if grad:  # base to tip colour along the petal, from UV.y
        uv = t.nodes.new('ShaderNodeUVMap'); s = t.nodes.new('ShaderNodeSeparateXYZ'); r = t.nodes.new('ShaderNodeValToRGB'); t.links.new(uv.outputs[0], s.inputs[0]); t.links.new(s.outputs['Y'], r.inputs[0])
        e = r.color_ramp.elements; e[0].color = (*lin(grad), 1); e[1].color = (*lin(col), 1); e[1].position = .75; last = r.outputs[0]
    if vary:
        o = t.nodes.new('ShaderNodeObjectInfo'); h = t.nodes.new('ShaderNodeHueSaturation'); mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 1 - vary; mr.inputs[4].default_value = 1 + vary * .5
        t.links.new(o.outputs['Random'], mr.inputs[0]); t.links.new(mr.outputs[0], h.inputs['Value'])
        if last: t.links.new(last, h.inputs['Color'])
        else: h.inputs['Color'].default_value = (*lin(col), 1)
        last = h.outputs[0]
    if last: t.links.new(last, I['Base Color'])
    return m

def mesh(name, v, f, m=None, uv=None, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    if uv:
        l = me.uv_layers.new(); 
        for p in me.polygons:
            for li, vi in zip(p.loop_indices, p.vertices): l.data[li].uv = uv[vi]
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if m: me.materials.append(m)
    return me
def obj(me, loc=(0, 0, 0), rot=(0, 0, 0), scale=1, mx=None, parent=None):
    o = bpy.data.objects.new(me.name, me); bpy.context.collection.objects.link(o)
    if mx is not None: o.matrix_world = mx
    else: o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    if parent: o.parent = parent
    return o
def grid(nu, nv, fn, m=None, name='g', close=False):
    v = []; uv = []; f = []
    for i in range(nu + 1):
        for j in range(nv + 1): u, w = i / nu, j / nv; v.append(fn(u, w)); uv.append((w, u))
    for i in range(nu):
        for j in range(nv): a = i * (nv + 1) + j; f.append((a, a + 1, a + nv + 2, a + nv + 1))
    return mesh(name, v, f, m, uv)
def solid(o, t, bevel=0, seg=3):
    a = o.modifiers.new('s', 'SOLIDIFY'); a.thickness = t; a.offset = 0
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg
    return o
def smooth(P, k=6):
    Q = []; g = lambda i: P[max(0, min(len(P) - 1, i))]
    for i in range(len(P) - 1):
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for j in range(k): t = j / k; Q.append(tuple(max(.001 if n == 0 else -99, .5 * (2 * b[n] + (c[n] - a[n]) * t + (2 * a[n] - 5 * b[n] + 4 * c[n] - d[n]) * t * t + (3 * b[n] - a[n] - 3 * c[n] + d[n]) * t ** 3)) for n in (0, 1)))
    return Q + [P[-1]]
def flame_mat():
    if 'flame' in mats: return mats['flame']
    m = bpy.data.materials.new('flame'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new; mats['flame'] = m
    uv = N('ShaderNodeUVMap'); s = N('ShaderNodeSeparateXYZ'); r = N('ShaderNodeValToRGB'); lw = N('ShaderNodeLayerWeight'); e = N('ShaderNodeEmission'); tr = N('ShaderNodeBsdfTransparent'); mx = N('ShaderNodeMixShader'); o = N('ShaderNodeOutputMaterial'); rp = N('ShaderNodeValToRGB'); mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; fd = N('ShaderNodeValToRGB')
    L(uv.outputs[0], s.inputs[0]); L(s.outputs['Y'], r.inputs[0]); L(r.outputs[0], e.inputs[0]); e.inputs[1].default_value = 1.15; c = r.color_ramp; c.elements[0].color = (*lin('#FFF3C4'), 1); c.elements[1].color = (*lin('#F2641C'), 1); x = c.elements.new(.45); x.color = (*lin('#FFC24E'), 1)
    lw.inputs[0].default_value = .5; L(lw.outputs['Facing'], rp.inputs[0]); rp.color_ramp.elements[0].color = (1, 1, 1, 1); rp.color_ramp.elements[0].position = .25; rp.color_ramp.elements[1].color = (0, 0, 0, 1); rp.color_ramp.elements[1].position = .92
    L(s.outputs['Y'], fd.inputs[0]); fd.color_ramp.elements[0].color = (1, 1, 1, 1); fd.color_ramp.elements[0].position = .6; fd.color_ramp.elements[1].color = (.15, .15, .15, 1)
    L(rp.outputs[0], mu.inputs[0]); L(fd.outputs[0], mu.inputs[1]); L(mu.outputs[0], mx.inputs[0]); L(tr.outputs[0], mx.inputs[1]); L(e.outputs[0], mx.inputs[2]); L(mx.outputs[0], o.inputs[0]); return m
def lathe(prof, m, seg=64, name='lathe', sm=0):
    if sm: prof = smooth(prof, sm)
    n = len(prof); v = [(r * math.cos(a), r * math.sin(a), z) for r, z in prof for a in (2 * math.pi * k / seg for k in range(seg))]
    f = [(i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + (k + 1) % seg, (i + 1) * seg + k) for i in range(n - 1) for k in range(seg)]
    return mesh(name, v, f, m)
def tube(pts, r, m, cyclic=False, name='tube', taper=False, res=6):
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.resolution_u = 6; s = c.splines.new('POLY' if len(pts) > 30 else 'NURBS'); s.points.add(len(pts) - 1)
    for i, (p, q) in enumerate(zip(s.points, pts)): p.co = (*q, 1); p.radius = 1 - .75 * i / len(pts) if taper else 1
    s.use_cyclic_u = cyclic
    if s.type == 'NURBS': s.order_u = min(4, len(pts)); s.use_endpoint_u = not cyclic
    c.materials.append(m); o = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(o); return o
def slab(pts, z, t, m, bevel=.03, name='slab', holes=()):
    """Flat shape with rounded edges, from an outline"""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = t / 2; c.bevel_depth = bevel; c.bevel_resolution = 3
    for P in (pts, *holes):
        s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = True
        for p, q in zip(s.points, P): p.co = (q[0], q[1], 0, 1)
    c.materials.append(m); o = bpy.data.objects.new(name, c); o.location.z = z; bpy.context.collection.objects.link(o); return o

# ---------- botany ----------
def leaf_mesh(L, W, m, lift=.12, curl=.15, name='leaf'):
    def f(u, w):
        x = (w - .5) * 2; wd = W * math.sin(math.pi * u ** .75) ** .85 if 0 < u < 1 else 0
        return (x * wd, u * L, lift * L * math.sin(math.pi * u) * (1 - .75 * x * x) - .05 * L * math.exp(-(x * 7) ** 2) + curl * L * u * u + .015 * L * math.sin(abs(x) * 6 + u * 26) * abs(x))
    return grid(18, 10, f, m, name)
def petal_mesh(L, W, cup, curl, m, ruffle=.03, name='petal', tip=.55, seed=0):
    q = random.Random(seed); a, b = q.random() * 6, q.random() * 6
    def f(u, w):
        u = math.sin(u * math.pi / 2); x = (w - .5) * 2; wd = W * (max(u, 0) ** tip) * (math.sqrt(max(0, 1 - ((u - .58) / .42) ** 2)) if u > .58 else 1); ed = 1 - .05 * x * x * u
        z = cup * L * (x * x) * u + curl * L * (u ** 3) + ruffle * L * math.sin(x * 5 + a) * u ** 2 + ruffle * L * .6 * math.sin(x * 11 + b) * u ** 4
        return (x * wd, u * L * ed, z)
    return grid(16, 12, f, m, name)
def rose(col, dark, r=1., layers=7, name='rose', key=None):
    """One joined mesh so hundreds of instances stay light"""
    m = mat('ros' + (key or col), col, .55, sss=.25, sheen=.3, vary=.18, grad=dark); V = []; F = []; U = []; q = random.Random(hash(name) % 999)
    for l in range(layers):
        k = l / (layers - 1); n = (3, 3, 4, 5, 6, 7, 8, 9)[l]; open_ = math.radians(8 + 74 * k ** 1.15); L = r * (.42 + .62 * k); W = r * (.27 + .3 * k)
        for i in range(n):
            pm = petal_mesh(L, W, .30 - .12 * k, -.10 - .34 * k, m, .022, tip=.5, seed=q.randrange(999)); a = 2 * math.pi * (i + .5 * (l % 2)) / n + q.uniform(-.12, .12)
            M = Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation((0, r * .02 * l, -r * .05 * l)) @ Matrix.Rotation(math.pi / 2 - open_ + q.uniform(-.06, .06), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Y')
            o = len(V); V += [M @ v.co for v in pm.vertices]; F += [tuple(x + o for x in p.vertices) for p in pm.polygons]
            uv = {}; [uv.__setitem__(vi, tuple(pm.uv_layers[0].data[li].uv)) for p in pm.polygons for li, vi in zip(p.loop_indices, p.vertices)]; U += [uv[j] for j in range(len(pm.vertices))]; bpy.data.meshes.remove(pm)
    return mesh(name, V, F, m, U)
def blossom(col, dark, r=1., n=5, name='blossom', key=None, cup=.25, rows=1, centre='#E9B949'):
    m = mat('blo' + (key or col), col, .55, sss=.25, sheen=.2, vary=.14, grad=dark); c = mat('stam' + centre, centre, .5, vary=.2); V = []; F = []; U = []; idx = []; q = random.Random(hash(name) % 999)
    for row in range(rows):
        for i in range(n):
            pm = petal_mesh(r * (1 - .25 * row), r * (.50 if n < 7 else .3), .16, .12 - .3 * (row == 0) * .6, m, .04, tip=.6, seed=q.randrange(999)); M = Matrix.Rotation(2 * math.pi * (i + row * .5) / n + q.uniform(-.08, .08), 4, 'Z') @ Matrix.Translation((0, 0, row * r * .05)) @ Matrix.Rotation(cup + row * .35 + q.uniform(-.08, .08), 4, 'X')
            o = len(V); V += [M @ v.co for v in pm.vertices]; F += [tuple(x + o for x in p.vertices) for p in pm.polygons]
            uv = {}; [uv.__setitem__(vi, tuple(pm.uv_layers[0].data[li].uv)) for p in pm.polygons for li, vi in zip(p.loop_indices, p.vertices)]; U += [uv[j] for j in range(len(pm.vertices))]; bpy.data.meshes.remove(pm)
    nf = len(F)
    for k in range(22):
        a, d = q.random() * 6.28, r * .17 * math.sqrt(q.random()); cx, cy, cz, s = math.cos(a) * d, math.sin(a) * d, r * (.13 + .06 * q.random()), r * .035; o = len(V)
        V += [Vector((cx + s * x, cy + s * y, cz + s * z)) for x, y, z in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]; U += [(0, 0)] * 6
        F += [tuple(o + x for x in t) for t in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    me = mesh(name, V, F, m, U); me.materials.append(c); 
    for p in me.polygons[nf:]: p.material_index = 1
    return me
def marigold(col='#F39A1E', dark='#D9650C', r=1., name='mari'):
    m = mat('mar' + col, col, .6, sss=.2, vary=.2, grad=dark); V = []; F = []; U = []; q = random.Random(3)
    for l in range(7):
        k = l / 6; n = 7 + l * 2
        for i in range(n):
            pm = petal_mesh(r * (.4 + .45 * k), r * .2, .1, .1 - .3 * k, m, .09, tip=.4, seed=q.randrange(999)); M = Matrix.Rotation(6.283 * (i + .5 * (l % 2)) / n + q.uniform(-.15, .15), 4, 'Z') @ Matrix.Translation((0, r * .06, r * (.28 - .3 * k))) @ Matrix.Rotation(math.radians(82 - 78 * k) + q.uniform(-.1, .1), 4, 'X')
            o = len(V); V += [M @ v.co for v in pm.vertices]; F += [tuple(x + o for x in p.vertices) for p in pm.polygons]; U += [(.5, (v.co.y / (r * .9))) for v in pm.vertices]; bpy.data.meshes.remove(pm)
    return mesh(name, V, F, m, U)
def face(d, spin=None):
    """Matrix pointing local +Z along d"""
    return Vector(d).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Rotation(R.random() * 6.28 if spin is None else spin, 4, 'Z')
def put(me, p, d=(0, 0, 1), s=1., spin=None): return obj(me, mx=Matrix.Translation(p) @ face(d, spin) @ Matrix.Scale(s, 4))

def foliage(pts, me, s, jitter=.5):
    for p, n in pts: put(me, p, Vector(n) + Vector((R.uniform(-1, 1), R.uniform(-1, 1), R.uniform(-1, 1))) * jitter, s * R.uniform(.7, 1.25))
def sph(c, r, n, sq=(1, 1, 1), zmin=-1):
    out = []
    while len(out) < n:
        v = Vector((R.gauss(0, 1), R.gauss(0, 1), R.gauss(0, 1))).normalized()
        if v.z >= zmin: out.append((Vector(c) + Vector((v.x * sq[0], v.y * sq[1], v.z * sq[2])) * r, v))
    return out
def ball(r, m, seg=32): return lathe([(max(1e-4, r * math.sin(t * math.pi / 18)), -r * math.cos(t * math.pi / 18)) for t in range(19)], m, seg, 'ball')
def bouquet(c, r, kinds, n, leaf, sq=(1, 1, .8), zmin=-.2, fs=.42):
    core = obj(ball(r * .8, mat('lfcore', '#5E7D55', .9)), c); core.scale = sq
    foliage(sph(c, r * .95, n * 5, sq, zmin), leaf, r * .5, .9)
    pts = []
    for p, v in sph(c, r, n * 14, sq, zmin):
        if all((p - q).length > r * fs * .92 for q, _ in pts): pts.append((p, v))
        if len(pts) >= n: break
    for p, v in pts: put(R.choice(kinds), p, v, r * fs * R.uniform(.75, 1.1))
def bell_mesh(m): return lathe([(.001, 1.0), (.1, 1.0), (.13, .96), (.13, .9), (.3, .84), (.4, .7), (.44, .5), (.5, .28), (.62, .12), (.76, .03), (.78, 0), (.76, -.03), (.7, -.02), (.56, .1), (.45, .28), (.38, .5), (.3, .7), (.001, .78)], m)
def scallop(w, h, n=9, notch=.5, pts=14):
    """Mughal plaque outline: straight sides that swell to points top and bottom"""
    out = []
    for i in range(4 * n * pts):
        a = 2 * math.pi * i / (4 * n * pts); out.append((math.cos(a) * w, math.sin(a) * h))
    return out
def render(name, webp=True):
    p = os.path.join(os.environ.get('RAW', '/tmp/claude-0/s/445246368196/scratchpad/raw'), name + '.png'); os.makedirs(os.path.dirname(p), exist_ok=True); bpy.context.scene.render.filepath = p; bpy.ops.render.render(write_still=True); print('RENDERED', p, flush=True)
