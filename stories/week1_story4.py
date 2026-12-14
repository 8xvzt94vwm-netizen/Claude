#!/usr/bin/env python3
"""Dr Shreeja - Week 1 Story 4 (informative, 15 s): baby's development / folic acid.
Visual direction: warm ivory, dusty rose, muted terracotta, sage green; handwritten text reveals,
soft medical illustrations (pregnancy test -> calendar -> developing embryo), gentle transitions.
1080x1920, 30fps. Poll-free story; no empty first frame."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import week1_story1 as S
from week1_story1 import W, H, FPS, clamp, out3, in3, back, inout, put, shadow_of, emoji

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Claude/stories/week1_story4.mp4"
DUR = 15.0
FD = "/home/user/Claude/stories/fonts/"
IVORY = (251, 246, 238); IVORY2 = (243, 235, 222); PAPER = (255, 253, 249)
ROSE = (214, 162, 160); ROSE_L = (238, 208, 202); ROSE_D = (196, 120, 122)
TERRA = (190, 118, 92); SAGE = (160, 178, 152); SAGE_D = (112, 134, 108); COCOA = (74, 56, 52)

def hand(size, w=600):  # text face (was handwriting; now elegant serif)
    f = ImageFont.truetype(FD + "CormorantGaramond.ttf", int(size * 0.9)); f.set_variation_by_axes([min(700, w + 100)]); return f
def serif(size, w=600):
    f = ImageFont.truetype(FD + "CormorantGaramond.ttf", size); f.set_variation_by_axes([w]); return f

def lerp(a, b, k): return a + (b - a) * k
def draw2x(w, h, fn, S2=2):
    im = Image.new("RGBA", (w * S2, h * S2), (0, 0, 0, 0)); fn(ImageDraw.Draw(im), S2)
    return im.resize((w, h), Image.LANCZOS)

# ---------------- handwritten text ----------------
def runs_sprite(runs, font):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    wt = sum(d.textlength(s, font=font) for s, _ in runs); p = 22
    asc, desc = font.getmetrics()
    im = Image.new("RGBA", (int(wt + 2 * p), asc + desc + 2 * p), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = p
    for s, col in runs:
        d.text((x, p), s, font=font, fill=col + (255,)); x += d.textlength(s, font=font)
    return im

def reveal(spr, p, soft=70):
    """left-to-right handwriting wipe"""
    if p <= 0: return None
    if p >= 1: return spr
    a = np.array(spr); xs = np.arange(spr.width)[None, :]
    m = np.clip((p * (spr.width + soft) - xs) / soft, 0, 1)
    a[..., 3] = (a[..., 3] * m).astype(np.uint8)
    return Image.fromarray(a, "RGBA")

# ---------------- background ----------------
def make_bg():
    g = np.zeros((H, W, 3), np.float32); y = np.linspace(0, 1, H)[:, None, None]
    g[:] = np.array((252, 248, 240), np.float32) * (1 - y) + np.array((244, 235, 222), np.float32) * y
    return Image.fromarray(g.astype(np.uint8)).convert("RGBA")
BG = make_bg()
BL = Image.new("RGBA", (W + 400, H + 400), (0, 0, 0, 0)); _d = ImageDraw.Draw(BL)
for (x, y, r, c) in [(260, 520, 340, (240, 208, 203, 150)), (1090, 1050, 380, (205, 216, 196, 130)),
                     (330, 1650, 330, (236, 214, 190, 150)), (1010, 420, 260, (240, 208, 203, 120))]:
    _d.ellipse([x - r, y - r, x + r, y + r], fill=c)
BL = BL.filter(ImageFilter.GaussianBlur(100))

def leaf_poly(ox, oy, ang, L, Wd, n=14):
    pts = []
    for i in range(n + 1):
        u = i / n; pts.append((u * L, Wd * math.sin(math.pi * u) ** .9))
    for i in range(n, -1, -1):
        u = i / n; pts.append((u * L, -Wd * math.sin(math.pi * u) ** .9))
    ca, sa = math.cos(ang), math.sin(ang)
    return [(ox + x * ca - y * sa, oy + x * sa + y * ca) for x, y in pts]

def sprig(w=300, h=620, seed=1):
    rnd = random.Random(seed)
    def fn(d, S2):
        pts = []
        for i in range(41):
            u = i / 40; pts.append(((w * .5 + 40 * math.sin(u * 2.4) - 30 * u) * S2, (h - 12 - u * (h - 40)) * S2))
        d.line(pts, fill=SAGE_D + (255,), width=5 * S2, joint="curve")
        for i in range(3, 41, 3):
            u = i / 40; x, y = pts[i]; side = 1 if (i // 3) % 2 else -1
            tang = math.atan2(pts[i + 0][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0])
            ang = tang + side * math.radians(55 + rnd.uniform(-8, 8))
            L = (92 - 52 * u) * S2; Wd = (26 - 11 * u) * S2
            col = SAGE if i % 2 else (176, 193, 168)
            d.polygon(leaf_poly(x, y, ang, L, Wd), fill=col + (255,))
            d.line([x, y, x + math.cos(ang) * L * .8, y + math.sin(ang) * L * .8], fill=SAGE_D + (160,), width=2 * S2)
    return draw2x(w, h, fn)
SPRIG_A, SPRIG_B = sprig(seed=2), sprig(260, 540, seed=5)
LEAF = draw2x(40, 24, lambda d, s: d.polygon(leaf_poly(2 * s, 12 * s, 0, 36 * s, 9 * s), fill=SAGE + (210,)))
random.seed(11)
MOTES = [dict(x=random.uniform(0, W), ph=random.uniform(0, 10), sp=random.uniform(28, 62), sw=random.uniform(20, 50),
              leaf=(i % 3 == 0), sc=random.uniform(.6, 1.1), rs=random.uniform(-50, 50)) for i in range(18)]
DOT = draw2x(16, 16, lambda d, s: d.ellipse([2 * s, 2 * s, 14 * s, 14 * s], fill=(255, 250, 240, 230)))

def draw_bg(c, t):
    c.alpha_composite(BG)
    ox, oy = int(-200 + 40 * math.sin(t * .5)), int(-200 + 30 * math.cos(t * .4))
    c.alpha_composite(BL.crop((-ox, -oy, -ox + W, -oy + H)))
    put(c, SPRIG_A, 1010, 150, .8, .8, rot=-12 + 3 * math.sin(t * .9))
    put(c, SPRIG_B, 120, 1690, 1, .9, rot=168 + 3 * math.sin(t * .8 + 1))
    for m in MOTES:
        y = H + 60 - ((t * m["sp"] + m["ph"] * 180) % (H + 160)); x = m["x"] + m["sw"] * math.sin(t * 1.1 + m["ph"])
        put(c, LEAF if m["leaf"] else DOT, x, y, m["sc"], .8, rot=(t * m["rs"]) % 360 if m["leaf"] else 0)

# ---------------- illustrations ----------------
# 1) pregnancy test (horizontal sprite, rotated on screen)
TW, TH = 740, 270
def test_base():
    def fn(d, s):
        d.rounded_rectangle([90 * s, 80 * s, 720 * s, 200 * s], 54 * s, fill=PAPER + (255,), outline=(226, 212, 200, 255), width=3 * s)
        d.rounded_rectangle([20 * s, 66 * s, 250 * s, 214 * s], 52 * s, fill=ROSE + (255,))
        for k in range(4): d.line([(60 + k * 22) * s, 92 * s, (60 + k * 22) * s, 188 * s], fill=ROSE_L + (255,), width=4 * s)
        d.rounded_rectangle([380 * s, 100 * s, 640 * s, 180 * s], 26 * s, fill=IVORY2 + (255,), outline=SAGE_D + (255,), width=4 * s)
        for k in range(3): d.ellipse([(292 + k * 26) * s, 130 * s, (308 + k * 26) * s, 146 * s], fill=ROSE_L + (255,))
        d.line([(660) * s, 140 * s, 700 * s, 140 * s], fill=SAGE + (255,), width=5 * s)
    return shadow_of(draw2x(TW, TH, fn), 14, 10, .22)
TEST_BASE = test_base()
WIN_C = (510, 140)
def draw_test(t, c0, c1, pulse):
    im = TEST_BASE.copy(); d = ImageDraw.Draw(im, "RGBA")
    def line(x, p, col, hh=44):
        if p <= 0: return
        d.rounded_rectangle([x - 6, WIN_C[1] - hh * p, x + 6, WIN_C[1] + hh * p], 6, fill=col + (int(255 * min(1, p * 1.5)),))
    line(WIN_C[0] - 60, c0, ROSE)
    line(WIN_C[0] + 60, c1, ROSE_D)
    return im

# 2) calendar
CWID, CHGT = 640, 640
GX0, GY0, GDX, GDY = 82, 215, 79, 74
def cell(d):  # day -> centre
    return GX0 + (d % 7) * GDX, GY0 + (d // 7) * GDY
def cal_base():
    def fn(d, s):
        d.rounded_rectangle([0, 0, CWID * s, CHGT * s], 44 * s, fill=PAPER + (255,), outline=(232, 220, 206, 255), width=3 * s)
        d.rounded_rectangle([0, 0, CWID * s, 112 * s], 44 * s, fill=ROSE + (255,)); d.rectangle([0, 70 * s, CWID * s, 112 * s], fill=ROSE + (255,))
        for rx in (170, 470): d.rounded_rectangle([(rx - 9) * s, -14 * s, (rx + 9) * s, 44 * s], 9 * s, fill=TERRA + (255,))
        for i, ch in enumerate("MTWTFSS"):
            f = serif(30 * s, 700); x, y = cell(i)[0] * s, 150 * s
            d.text((x, y), ch, font=f, fill=SAGE_D + (255,), anchor="mm")
        for n in range(1, 31):
            x, y = cell(n + 1)  # month starts on Tue
            d.text((x * s, y * s), str(n), font=serif(34 * s, 600), fill=COCOA + (210,), anchor="mm")
    return shadow_of(draw2x(CWID, CHGT, fn, 2), 16, 10, .24)
CAL_BASE = cal_base()
PAD = 40  # shadow padding not added by shadow_of (it adds only offset); keep coordinates 1:1
def draw_cal(t, days_done, circle_p, qpulse):
    im = CAL_BASE.copy(); d = ImageDraw.Draw(im, "RGBA")
    for n in range(1, 31):
        pass
    for k in range(days_done_count(days_done)):
        p = clamp(days_done - k) if False else 1
    return im
def days_done_count(x): return int(x)
def cal_marks(im, days_float, circle_p, t):
    d = ImageDraw.Draw(im, "RGBA")
    for k in range(int(days_float) + 1):
        p = clamp(days_float - k)
        if p <= 0: break
        x, y = cell(k + 2)  # day number (k+1) -> grid index k+2? (n+1)
        x, y = cell(k + 1 + 1)
        r = 24
        # pen stroke: two slashes
        a = clamp(p * 2); b = clamp(p * 2 - 1)
        d.line([x - r, y - r + 4, x - r + 2 * r * a, y - r + 4 + 2 * r * a * .92], fill=TERRA + (230,), width=6)
        if b > 0: d.line([x + r, y - r + 4, x + r - 2 * r * b, y - r + 4 + 2 * r * b * .92], fill=TERRA + (230,), width=6)
    if circle_p > 0:
        x, y = cell(15 + 1)
        r = 44 * out3(circle_p)
        d.ellipse([x - r, y - r, x + r, y + r], outline=ROSE_D + (255,), width=6, fill=(214, 162, 160, int(70 * circle_p)))
        qs = hand(70, 700); d.text((x, y - 4), "?", font=qs, fill=ROSE_D + (255,), anchor="mm")
    return im

# 3) embryo
EB = 640
def body_pt(s, c=(300, 330)):
    a = math.radians(-50 - 250 * s); R = 168 - 56 * s ** 2
    return c[0] + R * math.cos(a), c[1] + R * math.sin(a), a
def body_w(s): return 33 + 36 * math.exp(-((s - .07) / .1) ** 2) - 22 * s ** 1.5

def cells_layout(stage):  # stage 0..3 -> list (x,y,r)
    L = [[(0, 0, 82)],
         [(-54, 0, 62), (54, 0, 62)],
         [(-54, -52, 52), (-54, 52, 52), (54, -52, 52), (54, 52, 52)],
         [(-86, -52, 40), (-26, -52, 40), (-86, 52, 40), (-26, 52, 40), (26, -52, 40), (86, -52, 40), (26, 52, 40), (86, 52, 40)]]
    return L[stage]
def cells_at(prog):  # prog 0..3 continuous -> interpolated cell list
    k = int(min(prog, 2.999)); p = inout(prog - k)
    a, b = cells_layout(k), cells_layout(k + 1); out = []
    for i, (x, y, r) in enumerate(b):
        px, py, pr = a[i // 2]; out.append((lerp(px, x, p), lerp(py, y, p), lerp(pr, r, p)))
    return out

def draw_embryo(t, cell_prog, cells_a, emb_a, grow, neural, glow):
    S2 = 2; im = Image.new("RGBA", (EB * S2, EB * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    cx = cy = EB / 2 * S2
    # amniotic sac
    d.ellipse([cx - 300 * S2, cy - 300 * S2, cx + 300 * S2, cy + 300 * S2], fill=(255, 255, 255, 70), outline=ROSE_L + (255,), width=8)
    d.ellipse([cx - 270 * S2, cy - 270 * S2, cx + 270 * S2, cy + 270 * S2], outline=(255, 255, 255, 140), width=5)
    if cells_a > 0:
        for (x, y, r) in cells_at(cell_prog):
            x, y, r = x * S2 + cx, y * S2 + cy, r * S2
            d.ellipse([x - r, y - r, x + r, y + r], fill=ROSE_L + (int(255 * cells_a * .9),), outline=ROSE + (int(255 * cells_a),), width=int(6))
            nr = r * .38; d.ellipse([x - nr + r * .1, y - nr, x + nr + r * .1, y + nr], fill=ROSE + (int(190 * cells_a),))
            hr = r * .22; d.ellipse([x - r * .55, y - r * .6, x - r * .55 + hr, y - r * .6 + hr], fill=(255, 255, 255, int(200 * cells_a)))
    if emb_a > 0 and grow > 0:
        o = int(255 * emb_a)
        # yolk sac + stalk
        sx, sy = 300 + 34, 330 + 142
        d.line([(300 + 30) * S2, (330 + 62) * S2, sx * S2, sy * S2], fill=ROSE + (o,), width=9 * S2)
        yr = 46 * grow
        d.ellipse([(sx - yr) * S2, (sy - yr) * S2, (sx + yr) * S2, (sy + yr) * S2], fill=(240, 205, 180, o), outline=TERRA + (o,), width=5)
        n = 100; smax = grow
        pts = [(s := smax * i / n, body_pt(s)) for i in range(n + 1)]
        for s, (x, y, a) in pts:
            r = body_w(s) * S2
            d.ellipse([x * S2 - r - 5, y * S2 - r - 5, x * S2 + r + 5, y * S2 + r + 5], fill=ROSE + (o,))
        for s, (x, y, a) in pts:
            r = body_w(s) * S2
            d.ellipse([x * S2 - r, y * S2 - r, x * S2 + r, y * S2 + r], fill=ROSE_L + (o,))
        for s, (x, y, a) in pts:
            r = body_w(s) * S2 * .5; ox, oy = math.cos(a) * body_w(s) * .35 * S2, math.sin(a) * body_w(s) * .35 * S2
            d.ellipse([x * S2 + ox - r, y * S2 + oy - r, x * S2 + ox + r, y * S2 + oy + r], fill=(252, 232, 226, int(150 * emb_a)))
        # limb buds
        for sb in (.36, .7):
            if grow > sb:
                x, y, a = body_pt(sb); ix, iy = -math.cos(a), -math.sin(a); w = body_w(sb)
                bx, by = x + ix * (w + 12), y + iy * (w + 12)
                d.ellipse([(bx - 15) * S2, (by - 11) * S2, (bx + 15) * S2, (by + 11) * S2], fill=ROSE_L + (o,), outline=ROSE + (o,), width=5)
        # eye
        if grow > .15:
            x, y, a = body_pt(.1); w = body_w(.1); ex, ey = x - math.cos(a) * w * .35, y - math.sin(a) * w * .35
            d.ellipse([(ex - 5) * S2, (ey - 5) * S2, (ex + 5) * S2, (ey + 5) * S2], fill=COCOA + (int(220 * emb_a),))
        # neural tube (brain + spine) glow
        if neural > 0:
            gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(gl, "RGBA")
            spine = []
            for i in range(int(60 * neural) + 1):
                s = .02 + (grow - .06) * i / 60
                x, y, a = body_pt(s); w = body_w(s); spine.append(((x + math.cos(a) * w * .62) * S2, (y + math.sin(a) * w * .62) * S2, s))
            if len(spine) > 1:
                gd.line([(x, y) for x, y, _ in spine], fill=SAGE + (int(210 * (.55 + .45 * glow)),), width=int(30 * S2 / 2), joint="curve")
            hx, hy, ha = body_pt(.06); hr = body_w(.06) * S2 * (.9 + .1 * glow)
            gd.ellipse([hx * S2 - hr, hy * S2 - hr, hx * S2 + hr, hy * S2 + hr], fill=SAGE + (int(170 * neural * (.6 + .4 * glow)),))
            gl = gl.filter(ImageFilter.GaussianBlur(14))
            im.alpha_composite(gl)
            d = ImageDraw.Draw(im, "RGBA")
            if len(spine) > 1:
                d.line([(x, y) for x, y, _ in spine], fill=SAGE_D + (255,), width=9, joint="curve")
                for x, y, s in spine[::4]: d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=PAPER + (255,), outline=SAGE_D + (255,), width=3)
    return im.resize((EB, EB), Image.LANCZOS)

# 4) capsule
CAPS = draw2x(240, 112, lambda d, s: (
    d.rounded_rectangle([10 * s, 10 * s, 230 * s, 100 * s], 45 * s, fill=PAPER + (255,), outline=SAGE_D + (255,), width=4 * s),
    d.rounded_rectangle([10 * s, 10 * s, 125 * s, 100 * s], 45 * s, fill=SAGE + (255,)),
    d.rectangle([90 * s, 10 * s, 125 * s, 100 * s], fill=SAGE + (255,)),
    d.rounded_rectangle([10 * s, 10 * s, 230 * s, 100 * s], 45 * s, outline=SAGE_D + (255,), width=4 * s),
    d.rounded_rectangle([34 * s, 22 * s, 104 * s, 38 * s], 8 * s, fill=(255, 255, 255, 120))))
CAPS = shadow_of(CAPS, 10, 8, .25)
SPARK4 = draw2x(60, 60, lambda d, s: (d.polygon([(30 * s, 2 * s), (36 * s, 24 * s), (58 * s, 30 * s), (36 * s, 36 * s), (30 * s, 58 * s), (24 * s, 36 * s), (2 * s, 30 * s), (24 * s, 24 * s)], fill=(255, 244, 214, 255))))
PLUS = draw2x(36, 36, lambda d, s: (d.line([18 * s, 4 * s, 18 * s, 32 * s], fill=SAGE_D + (255,), width=5 * s), d.line([4 * s, 18 * s, 32 * s, 18 * s], fill=SAGE_D + (255,), width=5 * s)))

# text sprites
T1 = [runs_sprite([("Your baby's development", COCOA)], hand(96, 600)),
      runs_sprite([("begins before you may", COCOA)], hand(96, 600)),
      runs_sprite([("even know ", COCOA), ("you're pregnant.", TERRA)], hand(96, 700))]
T2 = [runs_sprite([("Folic acid", TERRA), (" helps protect", COCOA)], hand(82, 600)),
      runs_sprite([("against certain birth defects", COCOA)], hand(82, 600)),
      runs_sprite([("affecting the baby's", COCOA)], hand(82, 600)),
      runs_sprite([("brain and spine.", SAGE_D)], hand(82, 700))]
T3 = [runs_sprite([("That's why starting", COCOA)], hand(122, 700)),
      runs_sprite([("early matters.", TERRA)], hand(132, 700))]
def pill_label(txt, col):
    t = runs_sprite([(txt, col)], hand(60, 700)); w, h = t.width + 20, t.height
    bg = shadow_of(draw2x(w, h, lambda d, s: d.rounded_rectangle([2 * s, 2 * s, (w - 2) * s, (h - 2) * s], (h // 2) * s, fill=(255, 253, 249, 235))), 8, 5, .18)
    bg.alpha_composite(t, (10, 0)); return bg
LBL_BRAIN = pill_label("brain", SAGE_D); LBL_SPINE = pill_label("spine", SAGE_D); LBL_FA = pill_label("folic acid", TERRA)
MED = draw2x(190, 190, lambda d, s: d.ellipse([4 * s, 4 * s, 186 * s, 186 * s], fill=PAPER + (255,), outline=(232, 220, 206, 255), width=3 * s))
MED = shadow_of(MED, 12, 8, .2)

def appear(t, t0, d=.55):
    x = out3((t - t0) / d); return x, 46 * (1 - x)
def leave(t, t1, d=.5):
    x = in3((t - t1) / d); return 1 - x, -34 * x
def vis(t, t0, t1, d=.55, dl=.5):
    a, dy = appear(t, t0, d); b, dy2 = leave(t, t1, dl); return a * b, dy + dy2

def put_text(c, lines, t, t0, per, y0, lh, t_exit, size_scale=1.0, align_x=W / 2):
    a, dy = vis(t, t0, t_exit, .1, .5)
    for i, ln in enumerate(lines):
        p = (t - (t0 + i * per)) / per
        sp = reveal(ln, clamp(p))
        if sp is not None and a > 0: put(c, sp, align_x, y0 + i * lh + dy * .5, size_scale, a)

# timeline
T_TEST_OUT, T_CAL_IN, T_CAL_OUT = 3.75, 3.55, 6.95
T_EMB_IN, T_EMB_OUT = 6.9, 11.75
T_CLOSE = 11.9

def frame(t):
    c = Image.new("RGBA", (W, H)); draw_bg(c, t)
    # ---- text 1 (0.25 -> exit 7.0) ----
    put_text(c, T1, t, 0.15, 1.05, 330, 112, 6.95)
    # ---- scene 1: pregnancy test ----
    if t < T_TEST_OUT + .6:
        x = clamp(t / .6); sc = .92 + .08 * back(x, 1.5)
        a, dy = leave(t, T_TEST_OUT, .5); a = a if t > T_TEST_OUT else 1.0
        c0 = clamp((t - 1.0) / .35); c1 = out3((t - 1.8) / .6)
        img = draw_test(t, c0, c1, 0)
        put(c, img, W / 2 + dy * 2, 1040 + 8 * math.sin(t * 2.2), 1.28 * sc, a, rot=-14 + 2.5 * math.sin(t * 1.6))
        # result pulse rings
        if t > 1.8:
            u = (t - 1.8)
            for k in range(3):
                uu = u - k * .35
                if 0 < uu < 1.3:
                    r = 40 + 260 * out3(uu / 1.3); al = (1 - uu / 1.3) * .5 * a
                    ring = Image.new("RGBA", (int(2 * r + 8), int(2 * r + 8)), (0, 0, 0, 0))
                    ImageDraw.Draw(ring).ellipse([4, 4, 2 * r + 4, 2 * r + 4], outline=ROSE_D + (255,), width=5)
                    ang = math.radians(-14); ox, oy = WIN_C[0] - TW / 2, WIN_C[1] - TH / 2
                    px = W / 2 + 1.28 * sc * (ox * math.cos(-ang) - oy * math.sin(-ang)) + dy * 2
                    py = 1040 + 1.28 * sc * (ox * math.sin(-ang) + oy * math.cos(-ang))
                    put(c, ring, px, py, 1, al)
        if t > 1.95 and t < 3.4:
            for k in range(5):
                ph = t - 1.95 - k * .09; ang = k * 72 + 20
                if 0 < ph < .8:
                    put(c, SPARK4, W / 2 + 110 + math.cos(math.radians(ang)) * (70 + 150 * ph), 960 + math.sin(math.radians(ang)) * (70 + 150 * ph),
                        (.5 + .4 * (1 - ph)), (1 - ph / .8) * a)
    # ---- scene 2: calendar ----
    if T_CAL_IN - .1 < t < T_CAL_OUT + .6:
        a, dy = vis(t, T_CAL_IN, T_CAL_OUT, .6, .5)
        days = clamp((t - 4.15) / (14 * .11)) * 14
        cp = clamp((t - 5.85) / .5)
        img = cal_marks(CAL_BASE.copy(), days - 1e-6 if days < 14 else 14 - 1e-6, cp, t)
        put(c, img, W / 2, 1060 + dy, 1.12, a, rot=2.5 * math.sin(t * 1.3))
    # ---- scene 3: embryo ----
    if T_EMB_IN - .1 < t < T_EMB_OUT + .6:
        a, dy = vis(t, T_EMB_IN, T_EMB_OUT, .6, .5)
        cell_prog = clamp((t - 7.15) / 1.5) * 3
        cells_a = clamp((t - 6.95) / .4) * (1 - clamp((t - 8.7) / .7))
        emb_a = clamp((t - 8.7) / .7); grow = out3((t - 8.7) / 1.1)
        neural = clamp((t - 9.7) / 1.0); glow = .5 + .5 * math.sin(t * 5)
        EY = 1210 + 10 * math.sin(t * 1.6) + dy
        beat = 1 + .018 * max(0, math.sin(t * 7.8)) ** 4 * (1 if t > 9 else 0)
        emb = draw_embryo(t, cell_prog, cells_a, emb_a, grow, neural, glow)
        sc = 1.05 * beat
        put(c, emb, W / 2, EY, sc, a)
        def scr(x, y): return W / 2 + (x - EB / 2) * sc, EY + (y - EB / 2) * sc
        hx, hy, _ = body_pt(.06); sx_, sy_, _ = body_pt(.52)
        # leader lines + labels
        la = clamp((t - 10.2) / .4) * a
        if la > 0:
            hx2, hy2 = scr(hx, hy); lx = hx2 + 130; ly = hy2 - 40
            d = ImageDraw.Draw(c, "RGBA"); p = out3((t - 10.2) / .45)
            d.line([hx2 + 20, hy2 - 10, lerp(hx2 + 20, lx - 20, p), lerp(hy2 - 10, ly + 24, p)], fill=SAGE_D + (int(255 * la),), width=4)
            put(c, LBL_BRAIN, lx + 70, ly, 1, la * clamp((t - 10.45) / .3))
        lb = clamp((t - 10.55) / .4) * a
        if lb > 0:
            px2, py2 = scr(sx_, sy_); lx = px2 - 120; ly = py2 - 20
            d = ImageDraw.Draw(c, "RGBA"); p = out3((t - 10.55) / .45)
            d.line([px2 - 30, py2, lerp(px2 - 30, lx + 60, p), lerp(py2, ly + 20, p)], fill=SAGE_D + (int(255 * lb),), width=4)
            put(c, LBL_SPINE, lx - 20, ly, 1, lb * clamp((t - 10.8) / .3))
        # halo protecting spine at arrival
        if t > 10.85:
            u = t - 10.85
            for k in range(2):
                uu = u - k * .3
                if 0 < uu < 1.2:
                    px2, py2 = scr(sx_, sy_); r = 60 + 190 * out3(uu / 1.2)
                    ring = Image.new("RGBA", (int(2 * r + 8),) * 2, (0, 0, 0, 0))
                    ImageDraw.Draw(ring).ellipse([4, 4, 2 * r + 4, 2 * r + 4], outline=SAGE_D + (255,), width=5)
                    put(c, ring, px2, py2, 1, (1 - uu / 1.2) * .55 * a)
        # capsule flying in
        if 9.75 < t < 11.4:
            k = clamp((t - 9.75) / 1.05)
            px2, py2 = scr(sx_, sy_)
            x0, y0 = 1010, 1560; x1, y1 = px2 - 70, py2 + 10
            e = inout(k); x = lerp(x0, x1, e); y = lerp(y0, y1, e) - 140 * math.sin(math.pi * e)
            ca = (1 - in3((t - 11.0) / .35)) * a
            put(c, CAPS, x, y, 1 - .35 * in3((t - 11.0) / .35), ca, rot=-18 + 30 * e)
            put(c, LBL_FA, x + 40, y + 110, 1, ca * clamp((t - 9.95) / .3) * (1 - clamp((t - 10.8) / .3)))
            if k > 0:
                for q in range(4):
                    ph = (t - 9.8 - q * .17) % .7; put(c, PLUS, x + 120 - ph * 220 + q * 12, y + 60 * math.sin(ph * 6 + q) , .7, (1 - ph / .7) * .8 * ca)
        if 11.0 < t < 11.9:
            for q in range(6):
                ph = (t - 11.0) / .9; px2, py2 = scr(sx_, sy_); ang = q * 60
                put(c, SPARK4, px2 - 40 + math.cos(math.radians(ang)) * 120 * ph, py2 + math.sin(math.radians(ang)) * 120 * ph, .6 * (1 - ph) + .2, (1 - ph) * a)
    put_text(c, T2, t, 7.45, .85, 330, 106, T_EMB_OUT)
    # ---- closing ----
    if t > T_CLOSE:
        a, dy = appear(t, T_CLOSE, .5)
        for i, ln in enumerate(T3):
            p = (t - (T_CLOSE + .3 + i * .9)) / .9
            sp = reveal(ln, clamp(p), 90)
            if sp is not None: put(c, sp, W / 2, 790 + i * 150 + dy * .5, 1, 1)
        # hand-drawn underline
        u = clamp((t - (T_CLOSE + 2.1)) / .55)
        if u > 0:
            d = ImageDraw.Draw(c, "RGBA"); x0, x1 = 250, 830; pts = []
            for i in range(31):
                f = i / 30
                if f > u: break
                pts.append((x0 + (x1 - x0) * f, 1022 + 10 * math.sin(f * 6.0) - 6 * f))
            if len(pts) > 1: d.line(pts, fill=TERRA + (255,), width=7, joint="curve")
        # recap medallions
        xs = [230, 540, 850]; ys = 1350
        d = ImageDraw.Draw(c, "RGBA"); kk = clamp((t - (T_CLOSE + .8)) / 1.2)
        d.line([xs[0], ys, lerp(xs[0], xs[2], kk), ys], fill=SAGE_D + (200,), width=4)
        icons = [
            lambda: (draw_test(t, 1, 1, 0), .21, -14),
            lambda: (cal_marks(CAL_BASE.copy(), 13.99, 1, t), .26, 0),
            lambda: (draw_embryo(t, 3, 0, 1, 1, 1, .6), .3, 0)]
        for i, x in enumerate(xs):
            s, aa = S.pop(t, T_CLOSE + .8 + i * .4, .35)
            if aa <= 0: continue
            put(c, MED, x, ys, s, aa)
            im, isc, rot = icons[i]()
            put(c, im, x, ys, isc * s, aa, rot=rot)
        # sparkles
        if t > T_CLOSE + 1.9:
            for q in range(5):
                ph = (t * .8 + q * .2) % 1; put(c, SPARK4, 140 + q * 200 + 30 * math.sin(t + q), 1180 - 70 * ph, .5 * (1 - ph) + .15, (1 - ph) * .8)
    return c.convert("RGB")

# ---------------- audio ----------------
SR = 44100
def synth():
    n = int(SR * DUR); y = np.zeros(n, np.float32); rng = np.random.default_rng(5)
    def add(t0, sig):
        i = int(t0 * SR)
        if i < n: y[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d=.6, g=.35, harm=(1, .35, .15), dec=5):
        tt = np.arange(int(SR * d)) / SR
        s = sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm))
        return (s * np.exp(-tt * dec) * np.minimum(1, tt * 400) * g).astype(np.float32)
    def chirp(f0, f1, d, g=.4, dec=12):
        tt = np.linspace(0, d, int(SR * d), endpoint=False); ph = 2 * np.pi * (f0 * tt + (f1 - f0) * tt ** 2 / (2 * d))
        return (np.sin(ph) * np.exp(-tt * dec / d * 1.0) * np.minimum(1, tt * 600) * g).astype(np.float32)
    def scribble(t0, t1, g=.05):
        m = int(SR * (t1 - t0)); x = rng.standard_normal(m).astype(np.float32); x = np.convolve(x, np.ones(18) / 18, "same")
        tt = np.arange(m) / SR; env = (.55 + .45 * np.sin(2 * np.pi * 7 * tt)) ** 2
        add(t0, x * env * g * 3)
    def thud(t0, g=.55):
        add(t0, chirp(90, 52, .14, g, 5)); add(t0 + .16, chirp(80, 48, .12, g * .75, 5))
    add(0.0, tone(659, 1.0, .3)); add(0.08, tone(988, .8, .2))
    scribble(.2, 3.3); scribble(7.45, 10.8); scribble(12.2, 14.0)
    add(1.0, chirp(1800, 1300, .05, .25)); add(1.8, tone(784, .7, .3)); add(1.95, tone(1175, .8, .25))
    add(T_CAL_IN, chirp(400, 900, .3, .15, 4))
    for k in range(14): add(4.15 + k * .11, chirp(2300, 1500, .04, .22))
    add(5.85, chirp(1250, 560, .08, .4)); add(5.95, tone(880, .5, .2))
    for tt in (7.2, 7.7, 8.2): add(tt + .5, chirp(380, 760, .12, .35, 6))
    add(8.7, chirp(300, 900, .5, .15, 3))
    t0 = 9.3
    while t0 < 11.8: thud(t0); t0 += .85
    add(9.7, tone(523, 1.2, .2)); add(9.7, tone(784, 1.2, .15))
    add(10.25, chirp(1250, 560, .08, .35)); add(10.6, chirp(1250, 560, .08, .35))
    for i, f in enumerate((784, 988, 1319, 1568)): add(10.95 + i * .07, tone(f, .9, .2))
    add(T_CLOSE, chirp(500, 1000, .3, .12, 3))
    for i, f in enumerate((523, 659, 784)): add(T_CLOSE + .8 + i * .4, tone(f, .8, .3))
    for i, f in enumerate((523, 659, 784, 1047)): add(T_CLOSE + 2.3 + i * .09, tone(f, 1.3, .22))
    return (np.clip(y * .85, -1, 1) * 32767).astype(np.int16)

if __name__ == "__main__":
    aud = "/home/user/Claude/stories/_audio4.wav"
    with wave.open(aud, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(synth().tobytes())
    if len(sys.argv) > 2 and sys.argv[2] == "prev":
        ts = [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else (0, 1.4, 2.6, 3.9, 5.2, 6.2, 7.6, 8.3, 9.2, 10.0, 10.7, 11.3, 12.5, 13.5, 14.9)
        cols = 8; rows = (len(ts) + cols - 1) // cols
        sh = Image.new("RGB", (cols * 270, rows * 480))
        for i, tt in enumerate(ts): sh.paste(frame(tt).resize((270, 480)), ((i % cols) * 270, (i // cols) * 480))
        sh.save("/home/user/Claude/stories/_sheet4.jpg"); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", aud, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT],
                         stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", OUT)
