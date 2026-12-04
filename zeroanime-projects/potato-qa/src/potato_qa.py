"""Potato QA — Zeroanime scene engine.

One shared world (factory, conveyor, inspector rig, potatoes) drawn with faceted
polygons, filmed by locked cameras. All motion is a function of the global frame
index so continuity across cuts is exact.
"""
import math
import os
import random
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, N, SS = 960, 1280, 24, 240, 2
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STYLE_ID = "zeroanime-faceted-v1"


def hx(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


PRESET = {
    "deep_canopy": "#182521", "canopy_interior": "#273732", "fir_green": "#3B4C42",
    "moss_shade": "#64694D", "moss_light": "#857C4E", "slab_shadow": "#37443F",
    "slab_mid": "#59615B", "worn_slab_top": "#858476", "dry_path": "#9A876E",
    "dark_wood": "#3F3429", "timber_midtone": "#705641", "timber_highlight": "#A17854",
    "deep_water": "#253832", "moving_water_mid": "#526663", "distant_blue_gray": "#788A87",
    "haze_sage": "#A7B5AE", "far_light": "#CCD3CA", "sky_paper": "#E1DFCF",
    "warm_diffuse": "#C69B66", "beam_edge": "#EBC58A", "warm_glint": "#F6DDA9",
    "bone_linen_shade": "#9F9983", "linen_light": "#D4C2A0", "slate_cloth": "#465766",
    "reed_cloth": "#53675D", "terra_cotta_cloth": "#8E4E3A", "title_paper": "#F4F2E7",
    "script_gold": "#D7BE87", "caption_backing": "#2D3530",
}
# Project-specific roles translated from the preset (recorded in style-lock.md).
PROJECT = {
    "skin": "#B88762", "skin_light": "#D2A57C", "skin_shadow": "#86604A", "lip": "#8A4E44",
    "hair": "#241C18", "glove": "#7E98A3", "glove_shade": "#566E7A", "glove_light": "#A9BEC2",
    "potato": "#A2845A", "potato_light": "#CDAE7A", "potato_shade": "#6B573C",
    "potato_eye": "#4A3B28", "green_patch": "#7F8F48", "green_deep": "#5E7038",
    "sprout": "#D8D3A6", "metal": "#3E4945", "metal_light": "#77837C", "belt": "#2A3430",
    "belt_slat": "#3A4641", "bin_shade": "#5E3427", "bin_light": "#B06B4C",
    "floor": "#2F3A35", "floor_light": "#55584A",
}
P = {k: hx(v) for k, v in {**PRESET, **PROJECT}.items()}


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def rgba(c, a):
    return tuple(c[:3]) + (int(a * 255),)


# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, cx, cy, k, w=W, h=H, ss=SS):
        self.cx, self.cy, self.k, self.w, self.h, self.ss = cx, cy, k, w, h, ss

    def p(self, x, y):
        return (((x - self.cx) * self.k + self.w / 2) * self.ss,
                ((y - self.cy) * self.k + self.h / 2) * self.ss)

    def P(self, pts):
        return [self.p(x, y) for x, y in pts]

    def s(self, v):
        return v * self.k * self.ss


SHOTS = [
    {"id": "S010", "start": 0, "end": 71, "cam": (480, 640, 1.0),
     "camera": "Locked wide, front-on from the near side of the conveyor, slightly high; whole shed, window key at upper left"},
    {"id": "S020", "start": 72, "end": 131, "cam": (505, 640, 1.88),
     "camera": "Locked medium on the same axis, framed from the reject bin to the clipboard; reach, grip and lift"},
    {"id": "S030", "start": 132, "end": 191, "cam": (512, 600, 4.5),
     "camera": "Locked medium close-up on the same axis: face, gloved hand and hero potato under the window key"},
    {"id": "S040", "start": 192, "end": 239, "cam": (505, 640, 1.88),
     "camera": "Return to the S020 medium: lob into the bin, hand back to the rail, nod and glance upstream"},
]


def shot_for(f):
    for s in SHOTS:
        if s["start"] <= f <= s["end"]:
            return s
    raise ValueError(f)


def cam_for(f):
    return Cam(*shot_for(f)["cam"])


# ---------------------------------------------------------------- drawing helpers
def poly(d, cam, pts, fill):
    if len(pts) >= 3:
        d.polygon(cam.P(pts), fill=fill)


def line(d, cam, pts, fill, w):
    d.line(cam.P(pts), fill=fill, width=max(1, int(round(cam.s(w)))), joint="curve")


def ell(cx, cy, rx, ry, n=20, rot=0.0, a0=0.0, a1=2 * math.pi):
    cr, sr = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        t = a0 + (a1 - a0) * i / (n - (0 if a1 - a0 < 2 * math.pi - 1e-6 else 0))
        x, y = rx * math.cos(t), ry * math.sin(t)
        out.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return out


def dot(d, cam, x, y, r, fill):
    poly(d, cam, ell(x, y, r, r, 10), fill)


def capsule(d, cam, a, b, ra, rb, fill, n=7):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = []
    for i in range(n + 1):
        t = ang + math.pi / 2 + math.pi * i / n
        pts.append((a[0] + ra * math.cos(t), a[1] + ra * math.sin(t)))
    for i in range(n + 1):
        t = ang - math.pi / 2 + math.pi * i / n
        pts.append((b[0] + rb * math.cos(t), b[1] + rb * math.sin(t)))
    poly(d, cam, pts, fill)


def side_strip(a, b, ra, rb, side, frac=0.45):
    """Facet strip along one side of a tapered segment (side=+1 or -1)."""
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    nx, ny = -math.sin(ang) * side, math.cos(ang) * side
    return [(a[0] + nx * ra, a[1] + ny * ra), (b[0] + nx * rb, b[1] + ny * rb),
            (b[0] + nx * rb * (1 - 2 * frac), b[1] + ny * rb * (1 - 2 * frac)),
            (a[0] + nx * ra * (1 - 2 * frac), a[1] + ny * ra * (1 - 2 * frac))]


@lru_cache(maxsize=64)
def font(px):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", max(6, px))
    except OSError:
        return ImageFont.load_default(size=max(6, px))


def text(d, cam, x, y, s, size, fill, anchor="mm"):
    d.text(cam.p(x, y), s, font=font(int(cam.s(size))), fill=fill, anchor=anchor)


# ---------------------------------------------------------------- animation helpers
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def ease(t, kind="io"):
    t = clamp(t)
    if kind == "io":
        return t * t * t * (t * (6 * t - 15) + 10)
    if kind == "o":
        return 1 - (1 - t) ** 2
    if kind == "i":
        return t * t
    return t


def lerp(a, b, t):
    if isinstance(a, tuple):
        return tuple(a[i] + (b[i] - a[i]) * t for i in range(len(a)))
    return a + (b - a) * t


def keys(f, ks, kind="io"):
    if f <= ks[0][0]:
        return ks[0][1]
    if f >= ks[-1][0]:
        return ks[-1][1]
    for (f0, v0), (f1, v1) in zip(ks, ks[1:]):
        if f0 <= f <= f1:
            return lerp(v0, v1, ease((f - f0) / (f1 - f0), kind))


def catmull(pts, t):
    n = len(pts) - 1
    s = clamp(t) * n
    i = min(int(s), n - 1)
    u = s - i
    p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n)]
    return tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * u
                        + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * u * u
                        + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * u ** 3) for k in range(2))


def spline(f, f0, f1, pts, kind="io"):
    return catmull(pts, ease((f - f0) / (f1 - f0), kind))


FAST = [(95, 105), (190, 215)]  # single-frame exposure for fast contacts


def qf(f):
    """Character exposure: quiet action on twos, fast contacts on ones."""
    if any(a <= f <= b for a, b in FAST):
        return f
    return f - (f % 2)


# ---------------------------------------------------------------- timeline
V = 4.0                 # belt speed, world px per frame (left to right)
HERO_Y = 710            # far lane, nearest the inspector
GRIP_F, RELEASE_F, LAND_F = 100, 203, 210
REST_R = (432, 684)
BIN_LAND = (354, 637)
HERO_R = (14.0, 11.5)   # hero potato half-width, half-height


def hero_state(f):
    """Hero potato centre, yaw rotation and phase for global frame f."""
    q = qf(f)
    if f < GRIP_F:
        return (472 + V * (f - GRIP_F), HERO_Y), 0.25, "belt"
    if q <= 122:
        c = spline(q, GRIP_F, 122, [(472, 710), (479, 694), (494, 652), (505, 606)])
    elif q <= 186:
        c = keys(q, [(122, (505, 606)), (150, (507, 598)), (172, (507, 600)), (186, (512, 604))])
    elif f <= RELEASE_F:
        c = spline(f, 186, RELEASE_F, [(512, 604), (516, 606), (470, 598), (388, 602)], "i")
    else:
        c = None
    r = keys(q, [(122, 0.25), (128, 0.25), (138, 1.2), (156, -1.2), (176, -1.2), (186, -0.9), (203, -0.7)])
    if f <= RELEASE_F:
        return c, r, "hand"
    if f < LAND_F:
        t = f - RELEASE_F
        g = (BIN_LAND[1] - 602 + 2.0 * 7) * 2 / 49.0
        x = 388 + (BIN_LAND[0] - 388) * t / 7.0
        y = 602 - 2.0 * t + 0.5 * g * t * t
        return (x, y), -0.7 - 0.35 * t, "flight"
    b = 3.0 * math.sin(math.pi * clamp((f - LAND_F) / 4.0)) if f < LAND_F + 4 else 0.0
    return (BIN_LAND[0], BIN_LAND[1] - b), -0.7 - 0.35 * 7, "bin"


def lean_amount(q):
    return keys(q, [(0, 0.0), (82, 0.0), (98, 1.0), (104, 0.9), (122, 0.15), (184, 0.1),
                    (190, -0.25), (200, 1.0), (212, 0.35), (226, 0.0)])


def pose(f):
    q = qf(f)
    yaw = keys(q, [(0, -0.5), (30, -0.46), (50, -0.36), (70, -0.3), (90, -0.22), (100, -0.15),
                   (120, -0.1), (160, -0.08), (184, -0.12), (194, -0.5), (206, -0.55),
                   (220, -0.35), (228, -0.36), (239, -0.46)])
    if 166 <= q <= 182:
        env = math.sin(math.pi * (q - 166) / 16)
        yaw += 0.13 * env * math.sin(2 * math.pi * (q - 166) / 8)
    pitch = keys(q, [(0, 0.1), (40, 0.12), (52, 0.28), (70, 0.3), (90, 0.45), (100, 0.5),
                     (122, 0.46), (150, 0.52), (186, 0.42), (196, 0.35), (206, 0.42), (218, 0.3),
                     (222, 0.16), (227, 0.38), (233, 0.12), (239, 0.14)])
    gx = keys(q, [(0, -0.35), (44, -0.35), (48, -0.75), (60, -0.4), (96, -0.2), (110, 0.05),
                  (182, 0.05), (186, -0.85), (200, -0.5), (214, -0.3), (226, -0.2), (230, -0.75), (239, -0.6)])
    gy = keys(q, [(0, 0.3), (48, 0.45), (100, 0.7), (150, 0.55), (186, 0.5), (222, 0.3), (239, 0.35)])
    furrow = keys(q, [(0, 0.0), (150, 0.0), (158, 1.0), (182, 0.8), (200, 0.3), (222, 0.0)])
    smile = keys(q, [(0, 0.1), (148, 0.0), (158, -0.5), (200, -0.25), (224, 0.0), (230, 0.4), (239, 0.4)])
    blink = any(a <= f <= b for a, b in [(20, 22), (118, 119), (184, 186), (233, 234)])
    breath = math.sin(2 * math.pi * q / (3.6 * FPS))
    lean = lean_amount(q)

    # right hand: wrist W, hand direction u, finger curl, contact mode
    hc, hr, phase = hero_state(f)
    if q < 80:
        Wr, u, curl = REST_R, (0.25, 1.0), 0.55
    elif q <= GRIP_F:
        Wr = spline(q, 80, GRIP_F, [REST_R, (440, 670), (458, 678), (468, 687)])
        u = keys(q, [(80, (0.25, 1.0)), (94, (0.35, 1.0))])
        curl = keys(q, [(80, 0.55), (88, 0.05), (96, 0.1), (101, 0.85)])
    elif f <= RELEASE_F:
        over = ((-4, -HERO_R[1] - 9), (0.35, 1.0))
        under = ((-HERO_R[0] - 4, HERO_R[1] * 0.6), (1.0, -0.2))
        t = ease((q - 108) / 8.0)
        off = lerp(over[0], under[0], t)
        u = lerp(over[1], under[1], t)
        Wr = (hc[0] + off[0], hc[1] + off[1])
        curl = 0.85
    else:
        Wr = keys(f, [(RELEASE_F, (370, 609)), (207, (362, 612)), (212, (364, 614))], "o") if f <= 212 \
            else spline(q, 212, 226, [(364, 614), (392, 650), REST_R])
        u = keys(f, [(RELEASE_F, (1.0, -0.2)), (207, (0.6, 0.5)), (226, (0.25, 1.0))])
        curl = keys(f, [(RELEASE_F, 0.85), (205, 0.0), (220, 0.2), (226, 0.55)])
    mode = "under" if (phase == "hand" and q >= 112) else "over"
    return dict(f=f, q=q, yaw=yaw, pitch=pitch, gx=gx, gy=gy, furrow=furrow, smile=smile,
                blink=blink, breath=breath, lean=lean, Wr=Wr, u=u, curl=curl, mode=mode,
                hero=(hc, hr, phase), body_yaw=0.0, left="clipboard")


def make_T(p, hip=(540, 725), top=495):
    lean, breath = p["lean"], p["breath"]

    def T(x, y):
        h = clamp((hip[1] - y) / (hip[1] - top))
        return (x - 12 * lean * h, y + 8 * lean * h - 1.2 * breath * h * h)
    return T


# ---------------------------------------------------------------- potatoes
def potato_outline(cx, cy, rx, ry, rot, seed, n=9):
    rng = random.Random(seed)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n + rot
        j = 1 + rng.uniform(-0.1, 0.1)
        pts.append((cx + rx * j * math.cos(t), cy + ry * j * math.sin(t)))
    return pts


def draw_potato_facets(d, cam, cx, cy, rx, ry, rot, seed, base=None, shadow=True):
    base = base or P["potato"]
    if shadow:
        poly(d, cam, ell(cx + rx * 0.25, cy + ry * 0.75, rx * 1.0, ry * 0.42, 12), rgba(P["deep_canopy"], 0.55))
    out = potato_outline(cx, cy, rx, ry, rot, seed)
    poly(d, cam, out, mix(base, P["potato_shade"], 0.65))
    mid = [(cx - rx * 0.12 + (x - cx) * 0.84, cy - ry * 0.14 + (y - cy) * 0.82) for x, y in out]
    poly(d, cam, mid, base)
    hi = [(cx - rx * 0.55, cy - ry * 0.55), (cx - rx * 0.05, cy - ry * 0.72),
          (cx + rx * 0.12, cy - ry * 0.32), (cx - rx * 0.42, cy - ry * 0.1)]
    poly(d, cam, hi, mix(base, P["potato_light"], 0.8))
    rng = random.Random(seed * 7 + 1)
    for _ in range(2):
        ex, ey = rng.uniform(-0.5, 0.4), rng.uniform(-0.3, 0.4)
        dot(d, cam, cx + ex * rx, cy + ey * ry, max(0.7, rx * 0.07), P["potato_eye"])


# hero features: (theta around vertical axis, elevation)
HERO_EYES = [(-0.9, 0.2), (0.4, -0.35), (2.6, 0.1), (-2.2, -0.2), (1.0, 0.45)]
HERO_PATCH = (1.2, 0.08, 0.62)       # centre theta, elevation, angular radius
HERO_SPROUTS = [(1.05, 0.28), (1.45, -0.12)]


def hero_project(cx, cy, r, th, el, rx, ry, out=1.0):
    a = th + r
    z = math.cos(el) * math.cos(a)
    x = cx + rx * out * math.cos(el) * math.sin(a)
    y = cy - ry * out * math.sin(el)
    return x, y, z


def draw_hero(d, cam, c, r, shadow=True):
    cx, cy = c
    rx, ry = HERO_R
    if shadow:
        poly(d, cam, ell(cx + rx * 0.25, cy + ry * 0.75, rx, ry * 0.42, 12), rgba(P["deep_canopy"], 0.55))
    out = potato_outline(cx, cy, rx, ry, 0.0, 991, n=11)
    poly(d, cam, out, mix(P["potato"], P["potato_shade"], 0.65))
    mid = [(cx - rx * 0.12 + (x - cx) * 0.84, cy - ry * 0.14 + (y - cy) * 0.82) for x, y in out]
    poly(d, cam, mid, P["potato"])
    # green patch, clipped to the visible hemisphere
    pth, pel, prad = HERO_PATCH
    for layer, (scale, col) in enumerate([(1.0, P["green_patch"]), (0.6, P["green_deep"])]):
        pts, vis = [], 0
        for i in range(16):
            t = 2 * math.pi * i / 16
            th = pth + prad * scale * math.cos(t) / max(0.4, math.cos(pel))
            el = pel + prad * scale * 0.8 * math.sin(t)
            a = th + r
            if math.cos(a) < 0:
                vis += 0
                a = math.copysign(math.pi / 2, math.sin(a))
            else:
                vis += 1
            pts.append((cx + rx * 0.97 * math.cos(el) * math.sin(a), cy - ry * 0.97 * math.sin(el)))
        if vis:
            poly(d, cam, pts, rgba(col, 0.85 if layer == 0 else 0.7))
    hi = [(cx - rx * 0.55, cy - ry * 0.55), (cx - rx * 0.05, cy - ry * 0.72),
          (cx + rx * 0.12, cy - ry * 0.32), (cx - rx * 0.42, cy - ry * 0.1)]
    poly(d, cam, hi, rgba(P["potato_light"], 0.75))
    for th, el in HERO_EYES:
        x, y, z = hero_project(cx, cy, r, th, el, rx, ry, 0.9)
        if z > 0.1:
            poly(d, cam, ell(x, y, 1.1 * z + 0.3, 0.9, 8), P["potato_eye"])
    for th, el in HERO_SPROUTS:
        x0, y0, z0 = hero_project(cx, cy, r, th, el, rx, ry, 0.95)
        x1, y1, z1 = hero_project(cx, cy, r, th, el, rx, ry, 1.4)
        if z0 > -0.25:
            capsule(d, cam, (x0, y0), (x1, y1), 1.3, 1.6, P["sprout"])
            dot(d, cam, x1, y1, 1.9, mix(P["sprout"], P["title_paper"], 0.4))


def belt_potatoes():
    rng = random.Random(42)
    out = []
    for li, ly in enumerate([HERO_Y, 742, 772]):
        x, sc = -80.0, 1.0 + 0.06 * li
        while x < 1040:
            x += rng.uniform(44, 74) * sc
            base0 = x - V * 0  # position at frame 0
            if li == 0 and abs(((base0 - 72 + 560) % 1120) - 560) < 46:
                continue  # gap around the hero
            out.append(dict(x0=base0, y=ly + rng.uniform(-4, 4), rx=rng.uniform(10, 14) * sc,
                            ry=rng.uniform(8, 10.5) * sc, rot=rng.uniform(-0.4, 0.4), seed=rng.randrange(1 << 20),
                            tint=rng.uniform(-0.15, 0.15)))
    return out


POTATOES = belt_potatoes()


def belt_x(x0, f):
    return ((x0 + V * f + 80) % 1120) - 80


# ---------------------------------------------------------------- factory set
def draw_background(d, cam):
    """Static set plate: ceiling, wall, window, shelving, sign, lamp, floor, bin back."""
    rng = random.Random(7)
    poly(d, cam, [(-200, -200), (1200, -200), (1200, 700), (-200, 700)], P["canopy_interior"])
    # wall panels with faceted value shifts
    for i, x in enumerate(range(-120, 1100, 120)):
        c = mix(P["canopy_interior"], P["fir_green"], 0.25 + 0.35 * ((i * 37) % 5) / 4)
        poly(d, cam, [(x, 120), (x + 120, 120), (x + 120, 700), (x, 700)], c)
        poly(d, cam, [(x + 116, 120), (x + 120, 120), (x + 120, 700), (x + 116, 700)], rgba(P["deep_canopy"], 0.5))
    for _ in range(40):  # large mottling
        x, y = rng.uniform(-60, 1000), rng.uniform(130, 690)
        r = rng.uniform(20, 70)
        pts = potato_outline(x, y, r, r * rng.uniform(0.4, 0.9), rng.uniform(0, 3), rng.randrange(9999), 6)
        poly(d, cam, pts, rgba(rng.choice([P["slab_shadow"], P["moss_shade"], P["deep_canopy"]]), 0.18))
    # wainscot
    poly(d, cam, [(-200, 600), (1200, 600), (1200, 700), (-200, 700)], rgba(P["slab_shadow"], 0.7))
    # tall window
    wx0, wy0, wx1, wy1 = 40, 175, 330, 520
    poly(d, cam, [(wx0 - 14, wy0 - 14), (wx1 + 14, wy0 - 14), (wx1 + 14, wy1 + 22), (wx0 - 14, wy1 + 22)], P["dark_wood"])
    cols, rows = 3, 4
    for i in range(cols):
        for j in range(rows):
            x0 = wx0 + i * (wx1 - wx0) / cols + 5
            x1 = wx0 + (i + 1) * (wx1 - wx0) / cols - 5
            y0 = wy0 + j * (wy1 - wy0) / rows + 5
            y1 = wy0 + (j + 1) * (wy1 - wy0) / rows - 5
            warm = clamp((i + j) / 4.0)
            c = mix(P["far_light"], P["beam_edge"], warm * 0.8)
            if (i, j) == (0, 2):
                c = mix(c, P["haze_sage"], 0.6)
            poly(d, cam, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], c)
            poly(d, cam, [(x0, y1 - (y1 - y0) * 0.35), (x1, y1 - (y1 - y0) * 0.6), (x1, y1), (x0, y1)],
                 rgba(P["warm_glint"], 0.35 * warm))
            poly(d, cam, [(x0, y0), (x0 + 6, y0), (x0 + 6, y1), (x0, y1)], rgba(P["haze_sage"], 0.5))
    poly(d, cam, [(wx0 - 20, wy1 + 14), (wx1 + 22, wy1 + 14), (wx1 + 26, wy1 + 26), (wx0 - 24, wy1 + 26)], P["timber_highlight"])
    # clerestory band
    for i in range(6):
        x0 = 400 + i * 88
        poly(d, cam, [(x0, 170), (x0 + 74, 170), (x0 + 74, 232), (x0, 232)], mix(P["haze_sage"], P["far_light"], 0.3 + 0.1 * (i % 2)))
        poly(d, cam, [(x0, 222), (x0 + 74, 214), (x0 + 74, 232), (x0, 232)], rgba(P["distant_blue_gray"], 0.5))
    poly(d, cam, [(390, 232), (950, 232), (950, 242), (390, 242)], P["dark_wood"])
    # sign
    poly(d, cam, [(640, 268), (880, 268), (880, 312), (640, 312)], P["caption_backing"])
    poly(d, cam, [(640, 268), (880, 268), (880, 272), (640, 272)], rgba(P["script_gold"], 0.5))
    text(d, cam, 760, 291, "LINE 3 · GRADING", 17, P["title_paper"])
    # shelving with crates and sacks, softened into the far value group
    for sy in (430, 560):
        poly(d, cam, [(640, sy), (920, sy), (920, sy + 8), (640, sy + 8)], P["timber_midtone"])
    for x in (640, 912):
        poly(d, cam, [(x, 330), (x + 8, 330), (x + 8, 700), (x, 700)], P["dark_wood"])
    for k, (x, y, w2, h2) in enumerate([(652, 360, 110, 70), (772, 376, 120, 54), (656, 500, 96, 60), (770, 482, 128, 78)]):
        poly(d, cam, [(x, y), (x + w2, y), (x + w2, y + h2), (x, y + h2)], mix(P["timber_midtone"], P["fir_green"], 0.35))
        for s in range(1, 3):
            poly(d, cam, [(x, y + h2 * s / 3 - 2), (x + w2, y + h2 * s / 3 - 2), (x + w2, y + h2 * s / 3 + 1), (x, y + h2 * s / 3 + 1)], rgba(P["dark_wood"], 0.7))
        for pi_ in range(5):
            draw_potato_facets(d, cam, x + 14 + pi_ * (w2 - 24) / 4, y - 3, 9, 6, 0.2 * pi_, 300 + k * 10 + pi_,
                               base=mix(P["potato"], P["moss_shade"], 0.45), shadow=False)
    for k, (x, y) in enumerate([(660, 600), (735, 606), (820, 596)]):
        sack = potato_outline(x + 34, y + 46, 40, 50, 0.1 * k, 77 + k, 7)
        poly(d, cam, sack, mix(P["bone_linen_shade"], P["fir_green"], 0.45))
        poly(d, cam, [(x + 20, y + 10), (x + 48, y + 6), (x + 44, y + 40), (x + 18, y + 44)], rgba(P["linen_light"], 0.25))
    poly(d, cam, [(-200, 600), (1200, 600), (1200, 612), (-200, 612)], rgba(P["deep_canopy"], 0.25))
    # ceiling and trusses (near-dark top border)
    poly(d, cam, [(-200, -200), (1200, -200), (1200, 150), (-200, 150)], P["deep_canopy"])
    for x in range(-100, 1100, 210):
        poly(d, cam, [(x, 150), (x + 14, 150), (x + 120, -10), (x + 104, -10)], P["dark_wood"])
        poly(d, cam, [(x + 210, 150), (x + 196, 150), (x + 90, -10), (x + 106, -10)], P["dark_wood"])
        poly(d, cam, [(x + 104, -10), (x + 108, -10), (x + 10, 150), (x + 6, 150)], rgba(P["timber_highlight"], 0.55))
    poly(d, cam, [(-200, 132), (1200, 132), (1200, 156), (-200, 156)], P["dark_wood"])
    poly(d, cam, [(-200, 132), (1200, 132), (1200, 137), (-200, 137)], P["timber_midtone"])
    # hanging lamp
    line(d, cam, [(570, 150), (570, 214)], P["deep_canopy"], 2)
    poly(d, cam, [(552, 214), (588, 214), (612, 244), (528, 244)], P["slab_shadow"])
    poly(d, cam, [(552, 214), (566, 214), (546, 244), (528, 244)], P["slab_mid"])
    poly(d, cam, ell(570, 246, 13, 5, 12), P["warm_glint"])
    # floor below the conveyor
    poly(d, cam, [(-200, 700), (1200, 700), (1200, 1400), (-200, 1400)], P["floor"])
    for i in range(14):
        x = rng.uniform(-50, 950)
        y = rng.uniform(910, 1240)
        r = rng.uniform(40, 120)
        poly(d, cam, potato_outline(x, y, r, r * 0.25, 0, i, 6), rgba(P["slab_shadow"], 0.4))
    for k, a in enumerate((0.12, 0.12, 0.14)):
        sx = k * 22
        poly(d, cam, [(150 + sx, 930), (430 - sx, 915), (700 - sx, 1180), (280 + sx, 1230)], rgba(P["warm_diffuse"], a))
    # reject bin: back wall and interior pile
    poly(d, cam, [(300, 646), (410, 646), (404, 630), (306, 630)], P["bin_shade"])
    poly(d, cam, [(306, 630), (404, 630), (404, 618), (306, 618)], mix(P["terra_cotta_cloth"], P["dark_wood"], 0.4))
    for k, (x, y) in enumerate([(322, 640), (340, 643), (378, 641), (395, 644), (360, 645)]):
        draw_potato_facets(d, cam, x, y, 11, 8, 0.3 * k, 500 + k, base=mix(P["potato"], P["green_patch"], 0.45), shadow=False)


def draw_bin_front(d, cam):
    poly(d, cam, [(298, 646), (412, 646), (412, 720), (298, 720)], P["terra_cotta_cloth"])
    poly(d, cam, [(298, 646), (330, 646), (330, 720), (298, 720)], P["bin_light"])
    poly(d, cam, [(298, 644), (412, 644), (412, 650), (298, 650)], mix(P["bin_light"], P["beam_edge"], 0.3))
    for y in (668, 690):
        poly(d, cam, [(298, y), (412, y), (412, y + 3), (298, y + 3)], rgba(P["bin_shade"], 0.8))
    text(d, cam, 356, 680, "REJECT", 13, rgba(P["title_paper"], 0.85))


def draw_belt(d, cam, f, skip_hero=False):
    poly(d, cam, [(-200, 697), (1200, 697), (1240, 800), (-240, 800)], P["belt"])
    for i in range(40):
        xf = ((i * 36 + V * f) % (36 * 40)) - 200
        xn = 480 + (xf - 480) * 1.1
        line(d, cam, [(xf, 698), (xn, 799)], P["belt_slat"], 2.2)
    items = []
    for p_ in POTATOES:
        items.append((p_["y"], "p", p_))
    hc, hr, phase = hero_state(f)
    if phase == "belt" and not skip_hero:
        items.append((hc[1], "h", None))
    for _, kind, p_ in sorted(items, key=lambda t: t[0]):
        if kind == "h":
            draw_hero(d, cam, hc, hr)
        else:
            x = belt_x(p_["x0"], f)
            base = mix(P["potato"], P["potato_light"] if p_["tint"] > 0 else P["potato_shade"], abs(p_["tint"]))
            draw_potato_facets(d, cam, x, p_["y"], p_["rx"], p_["ry"], p_["rot"], p_["seed"], base=base)
    # far rail (drawn over the belt edge, in front of the inspector's hips)
    poly(d, cam, [(-200, 684), (1200, 684), (1200, 698), (-200, 698)], P["metal"])
    poly(d, cam, [(-200, 684), (1200, 684), (1200, 687), (-200, 687)], P["metal_light"])
    # near rail, side panel, legs
    poly(d, cam, [(-240, 800), (1240, 800), (1240, 814), (-240, 814)], P["metal_light"])
    poly(d, cam, [(-240, 814), (1240, 814), (1240, 905), (-240, 905)], P["metal"])
    poly(d, cam, [(-240, 814), (1240, 814), (1240, 820), (-240, 820)], rgba(P["deep_canopy"], 0.6))
    poly(d, cam, [(120, 905), (330, 814), (520, 814), (300, 905)], rgba(P["metal_light"], 0.25))
    for x in (-80, 160, 480, 800, 1040):
        poly(d, cam, [(x, 814), (x + 3, 814), (x + 3, 905), (x, 905)], rgba(P["deep_canopy"], 0.7))
        for y in (826, 893):
            dot(d, cam, x + 12, y, 2.2, P["metal_light"])
    for x in (110, 470, 830):
        poly(d, cam, [(x, 905), (x + 22, 905), (x + 22, 1125), (x, 1125)], P["metal"])
        poly(d, cam, [(x, 905), (x + 7, 905), (x + 7, 1125), (x, 1125)], P["metal_light"])
        poly(d, cam, [(x - 10, 1120), (x + 32, 1120), (x + 32, 1130), (x - 10, 1130)], P["deep_canopy"])
    poly(d, cam, [(110, 1040), (852, 1040), (852, 1050), (110, 1050)], P["metal"])


def draw_foreground(d, cam):
    """Near-dark asymmetric framing: pillar, sacks, crate of potatoes."""
    poly(d, cam, [(-200, -200), (34, -200), (34, 1500), (-200, 1500)], P["deep_canopy"])
    poly(d, cam, [(28, -200), (34, -200), (34, 1500), (28, 1500)], rgba(P["timber_midtone"], 0.6))
    for k, (x, y, r) in enumerate([(820, 1190, 120), (930, 1120, 110), (700, 1270, 110)]):
        poly(d, cam, potato_outline(x, y, r, r * 0.8, 0.2 * k, 900 + k, 7), mix(P["deep_canopy"], P["dark_wood"], 0.3 * k))
        poly(d, cam, [(x - r * 0.6, y - r * 0.55), (x - r * 0.1, y - r * 0.75), (x - r * 0.3, y - r * 0.4)],
             rgba(P["timber_midtone"], 0.45))
    poly(d, cam, [(-40, 1150), (250, 1150), (260, 1500), (-40, 1500)], P["dark_wood"])
    poly(d, cam, [(-40, 1150), (250, 1150), (250, 1162), (-40, 1162)], P["timber_midtone"])
    for i in range(6):
        draw_potato_facets(d, cam, 10 + i * 42, 1146 - (i % 2) * 6, 22, 15, 0.3 * i, 700 + i,
                           base=mix(P["potato"], P["deep_canopy"], 0.45), shadow=False)


# ---------------------------------------------------------------- inspector rig
SHOULDER_R, SHOULDER_L = (488, 584), (592, 584)
HEAD_C = (540, 522)
L_UP, L_LO = 64, 60


def ik(S, Hn, l1=L_UP, l2=L_LO):
    dx, dy = Hn[0] - S[0], Hn[1] - S[1]
    d0 = math.hypot(dx, dy)
    d = clamp(d0, 1e-3, l1 + l2 - 0.05)
    ux, uy = dx / d0, dy / d0
    Hc = (S[0] + ux * d, S[1] + uy * d)
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0))
    M = (S[0] + ux * a, S[1] + uy * a)
    e1 = (M[0] - uy * h, M[1] + ux * h)
    e2 = (M[0] + uy * h, M[1] - ux * h)
    score = lambda e: -0.3 * e[0] + e[1]
    return (e1 if score(e1) > score(e2) else e2), Hc


def draw_glove(d, cam, Wr, u, curl, side=1, layer="all"):
    """Gloved right hand. Wr wrist, u palm direction. side flips thumb."""
    ln = math.hypot(*u)
    ux, uy = u[0] / ln, u[1] / ln
    nx, ny = -uy * side, ux * side
    if layer in ("all", "palm"):
        palm = [(Wr[0] + nx * 5, Wr[1] + ny * 5), (Wr[0] + ux * 12 + nx * 6.5, Wr[1] + uy * 12 + ny * 6.5),
                (Wr[0] + ux * 13 - nx * 6.5, Wr[1] + uy * 13 - ny * 6.5), (Wr[0] - nx * 5, Wr[1] - ny * 5)]
        poly(d, cam, palm, P["glove"])
        poly(d, cam, [palm[0], palm[1], ((palm[1][0] + palm[2][0]) / 2, (palm[1][1] + palm[2][1]) / 2),
                      ((palm[0][0] + palm[3][0]) / 2, (palm[0][1] + palm[3][1]) / 2)], P["glove_light"])
    if layer in ("all", "fingers"):
        base_ang = math.atan2(uy, ux)
        for i in range(4):
            off = -4.8 + 3.2 * i
            b = (Wr[0] + ux * 12.5 + nx * off, Wr[1] + uy * 12.5 + ny * off)
            a1 = base_ang + side * (-(curl * 0.9) - 0.08 * (i - 1.5))
            l1, l2 = 6.5 - abs(i - 1.2) * 0.6, 5.0 - abs(i - 1.2) * 0.4
            m = (b[0] + math.cos(a1) * l1, b[1] + math.sin(a1) * l1)
            a2 = a1 - side * curl * 1.4
            t = (m[0] + math.cos(a2) * l2, m[1] + math.sin(a2) * l2)
            capsule(d, cam, b, m, 2.3, 2.1, P["glove_shade"] if i % 2 else P["glove"])
            capsule(d, cam, m, t, 2.1, 1.8, P["glove"])
            dot(d, cam, m[0], m[1], 1.0, rgba(P["glove_shade"], 0.8))
    if layer in ("all", "thumb"):
        b = (Wr[0] + ux * 4 - nx * 5.5, Wr[1] + uy * 4 - ny * 5.5)
        a1 = math.atan2(uy, ux) + side * (0.9 - curl * 0.2)
        m = (b[0] + math.cos(a1) * 6, b[1] + math.sin(a1) * 6)
        a2 = a1 + side * curl * 0.9
        t = (m[0] + math.cos(a2) * 5, m[1] + math.sin(a2) * 5)
        capsule(d, cam, b, m, 2.8, 2.4, P["glove"])
        capsule(d, cam, m, t, 2.4, 2.0, P["glove_light"])


def ept(c, rx, ry, deg, k):
    a = math.radians(deg)
    return (c[0] + rx * k * math.cos(a), c[1] + ry * k * math.sin(a))


def draw_cradle(d, cam, Wr, c, layer):
    """Right glove holding the hero potato from below (palm under, fingers wrap the front)."""
    rx, ry = HERO_R
    if layer == "palm":
        palm = [(Wr[0] - 1, Wr[1] - 5), ept(c, rx, ry, 150, 1.0), ept(c, rx, ry, 95, 1.12),
                ept(c, rx, ry, 55, 1.15), (Wr[0] + 4, Wr[1] + 7)]
        poly(d, cam, palm, P["glove_shade"])
        poly(d, cam, [palm[0], palm[1], palm[2], (Wr[0] + 2, Wr[1] + 1)], P["glove"])
        return
    for i in range(4):
        b = 62 - i * 24
        p0, p1, p2 = ept(c, rx, ry, b, 1.12), ept(c, rx, ry, b - 26, 1.1), ept(c, rx, ry, b - 52, 0.72)
        capsule(d, cam, p0, p1, 2.5, 2.3, P["glove_shade"] if i % 2 else P["glove"])
        capsule(d, cam, p1, p2, 2.3, 2.0, P["glove"])
        dot(d, cam, p2[0], p2[1], 1.2, P["glove_light"])
    t0, t1, t2 = (Wr[0] + 2, Wr[1] - 4), ept(c, rx, ry, 195, 1.08), ept(c, rx, ry, 228, 0.62)
    capsule(d, cam, t0, t1, 3.0, 2.6, P["glove"])
    capsule(d, cam, t1, t2, 2.6, 2.2, P["glove_light"])


def draw_neck_torso(d, cam, T, p):
    by = p.get("body_yaw", 0.0)
    sq = 0.78 + 0.22 * math.cos(by)
    sh = math.sin(by) * 14

    def B(x, y, front=False):
        x2 = 540 + (x - 540) * sq + (sh if front else sh * 0.3)
        return T(x2, y)

    # neck
    hc = T(*HEAD_C)
    poly(d, cam, [B(532, 538), B(549, 538), B(552, 574), B(528, 574)], P["skin_shadow"])
    poly(d, cam, [B(532, 538), B(541, 538), B(539, 574), B(528, 574)], P["skin"])
    poly(d, cam, [B(532, 546), B(549, 546), B(549, 552), B(532, 556)], rgba(P["deep_canopy"], 0.3))
    coat = [(522, 566), (488, 578), (472, 604), (474, 650), (468, 730), (612, 730), (606, 650), (608, 604), (592, 578), (558, 566)]
    poly(d, cam, [B(*q) for q in coat], P["bone_linen_shade"])
    lit = [(522, 566), (488, 578), (472, 604), (474, 650), (468, 730), (532, 730), (530, 640), (536, 598)]
    poly(d, cam, [B(*q) for q in lit], P["linen_light"])
    poly(d, cam, [B(488, 578), (B(472, 604)), B(476, 604), B(492, 582)], rgba(P["warm_glint"], 0.6))
    # undershirt V and lapels
    poly(d, cam, [B(526, 566, True), B(540, 600, True), B(554, 566, True)], P["slate_cloth"])
    poly(d, cam, [B(522, 566, True), B(540, 604, True), B(532, 612, True), B(512, 574, True)], mix(P["linen_light"], P["title_paper"], 0.3))
    poly(d, cam, [B(558, 566, True), B(540, 604, True), B(548, 612, True), B(568, 574, True)], P["bone_linen_shade"])
    # apron bib + straps
    line(d, cam, [B(516, 612, True), B(526, 570, True)], P["reed_cloth"], 3.5)
    line(d, cam, [B(566, 612, True), B(556, 570, True)], mix(P["reed_cloth"], P["fir_green"], 0.5), 3.5)
    apron = [(512, 610), (570, 610), (580, 730), (502, 730)]
    poly(d, cam, [B(*q, True) for q in apron], P["reed_cloth"])
    poly(d, cam, [B(545, 610, True), B(570, 610, True), B(580, 730, True), B(548, 730, True)], mix(P["reed_cloth"], P["fir_green"], 0.55))
    poly(d, cam, [B(522, 646, True), B(552, 646, True), B(552, 668, True), B(522, 668, True)], mix(P["reed_cloth"], P["moss_shade"], 0.4))
    line(d, cam, [B(546, 642, True), B(549, 662, True)], P["warm_diffuse"], 1.6)  # pencil in pocket
    # waist tie
    poly(d, cam, [B(470, 662), B(610, 662), B(610, 668), B(470, 668)], mix(P["reed_cloth"], P["fir_green"], 0.3))


def head_points(cx, cy, rx, ry, yaw, n=24):
    chin = rx * 0.35 * math.sin(yaw)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = math.cos(t), math.sin(t)
        if y > 0:  # jaw narrows toward chin
            x *= 1 - 0.22 * y
        pts.append((cx + rx * x + (chin * y if y > 0 else 0), cy + ry * y))
    return pts


def draw_head(d, cam, T, p, mesh=True):
    yaw, pitch = p["yaw"], p["pitch"]
    cx, cy = T(*HEAD_C)
    cy += pitch * 3
    rx, ry = 20, 26
    fs = lambda th: cx + rx * math.sin(th + yaw)
    fz = lambda th: math.cos(th + yaw)
    # bun (behind the crown)
    bx, by = cx - math.sin(yaw) * rx * 0.85, cy - ry * 0.78 + pitch * 3
    poly(d, cam, ell(bx, by, 11, 10, 14), P["hair"])
    poly(d, cam, ell(bx, by, 12.5, 11.5, 14), rgba(P["linen_light"], 0.35))
    head = head_points(cx, cy, rx, ry, yaw)
    poly(d, cam, head, P["skin_shadow"])
    term = lambda y: cx + 8 + rx * math.sin(yaw) * 0.6 - 0.12 * (y - cy)
    lit = [(min(x, term(y)), y) for x, y in head]
    poly(d, cam, lit, P["skin"])
    poly(d, cam, [(x, y) for x, y in lit if x < cx - rx * 0.55 or y < cy - ry * 0.5][:12] or lit[:3],
         rgba(P["skin_light"], 0.0))
    # warm rim from the window on the screen-left cheek
    rim = [(cx - rx * 0.98, cy - ry * 0.2), (cx - rx * 0.8, cy - ry * 0.55), (cx - rx * 0.72, cy - ry * 0.5), (cx - rx * 0.88, cy + ry * 0.15)]
    poly(d, cam, rim, rgba(P["skin_light"], 0.9))
    # ear on the far-from-yaw side
    if fz(math.pi / 2) > 0.05:
        ex = fs(math.pi / 2) - 1
        poly(d, cam, ell(ex, cy + 2 + pitch * 4, 3.6, 6, 10), P["skin_shadow"])
        poly(d, cam, ell(ex - 0.6, cy + 2 + pitch * 4, 1.6, 3.6, 8), rgba(P["lip"], 0.5))
    if fz(-math.pi / 2) > 0.05:
        ex = fs(-math.pi / 2) + 1
        poly(d, cam, ell(ex, cy + 2 + pitch * 4, 3.6, 6, 10), P["skin"])
    # hair under the net
    hl = cy - ry * 0.42 + pitch * 5
    hair = ell(cx, cy, rx + 1.6, ry + 1.6, 18, 0, math.pi * 1.05, math.pi * 1.95)
    hair = [(x, y) for x, y in hair]
    mid = fs(0)
    hair += [(cx + rx * 0.98, hl + 6), (mid + 6, hl - 1), (mid, hl + 2), (mid - 7, hl - 1), (cx - rx * 0.98, hl + 6)]
    poly(d, cam, hair, P["hair"])
    net = ell(cx, cy - 2, rx + 2.6, ry + 2.2, 18, 0, math.pi * 1.0, math.pi * 2.0)
    net += [(cx + rx * 1.0, hl + 2), (cx - rx * 1.0, hl + 2)]
    poly(d, cam, net, rgba(P["linen_light"], 0.32))
    line(d, cam, [(cx - rx * 1.02, hl + 2), (mid, hl - 3), (cx + rx * 1.02, hl + 2)], rgba(P["linen_light"], 0.75), 1.1)
    if mesh and cam.k >= 1.5:
        for i in range(-4, 5):
            for j in range(4):
                x = cx + i * 4.2 + (j % 2) * 2.1
                y = cy - ry * 0.92 + j * 4.2 + abs(i) * 0.6
                if y < hl - 1 and ((x - cx) / (rx + 1)) ** 2 + ((y - cy) / (ry + 1)) ** 2 < 1:
                    dot(d, cam, x, y, 0.35, rgba(P["linen_light"], 0.55))
    # brows
    for th in (-0.42, 0.42):
        z = fz(th)
        if z <= 0.1:
            continue
        ex, ey = fs(th), cy - 2 + pitch * 5
        inner = 1 if th < 0 else -1  # direction toward nose
        w2 = 4.2 * z
        dip = p["furrow"] * 1.6
        line(d, cam, [(ex - w2 * inner, ey - 6.5 + 0.3), (ex + w2 * inner, ey - 6.2 + dip)], P["hair"], 1.4)
    # eyes
    for th in (-0.42, 0.42):
        z = fz(th)
        if z <= 0.15:
            continue
        ex, ey = fs(th), cy - 1 + pitch * 5
        w2 = 3.0 * z
        if p["blink"]:
            line(d, cam, [(ex - w2, ey), (ex, ey + 0.9), (ex + w2, ey)], P["hair"], 1.0)
            continue
        oh = 1.5 * (1 - 0.35 * p["pitch"])
        poly(d, cam, [(ex - w2, ey), (ex, ey - oh), (ex + w2, ey), (ex, ey + oh * 0.8)], mix(P["linen_light"], P["skin_shadow"], 0.25))
        ix = ex + clamp(p["gx"], -1, 1) * w2 * 0.45
        iy = ey + clamp(p["gy"], -1, 1) * 0.5
        poly(d, cam, ell(ix, iy, 1.25 * max(z, 0.5), 1.25, 8), P["hair"])
        line(d, cam, [(ex - w2 - 0.3, ey + 0.1), (ex, ey - oh - 0.2), (ex + w2 + 0.3, ey + 0.1)], P["hair"], 0.9)
    # nose
    nx_ = fs(0) + rx * 0.08 * math.sin(yaw)
    ny = cy + 7 + pitch * 5
    side = 1 if yaw <= 0 else -1
    poly(d, cam, [(nx_ + 1.0, cy - 1 + pitch * 5), (nx_ + 2.6 * side + 1.5, ny + 0.5), (nx_ - 0.5, ny + 1.2)], P["skin_shadow"])
    poly(d, cam, [(nx_ - 2.2, ny), (nx_ + 2.4, ny), (nx_ + 1, ny + 1.4)], rgba(P["lip"], 0.8))
    dot(d, cam, nx_ - 1.0, ny - 1.2, 0.9, rgba(P["skin_light"], 0.9))
    # mouth
    mx, my = fs(0) * 0.95 + cx * 0.05, cy + 14.5 + pitch * 4
    mw = 4.8 * (0.6 + 0.4 * math.cos(yaw))
    sm = p["smile"]
    line(d, cam, [(mx - mw, my - sm * 1.2), (mx, my + sm * 0.4), (mx + mw, my - sm * 1.2)], P["lip"], 1.3)
    poly(d, cam, [(mx - mw * 0.6, my + 1.0), (mx + mw * 0.6, my + 1.0), (mx, my + 2.3)], rgba(P["lip"], 0.45))
    # blush and chin shadow
    poly(d, cam, ell(fs(-0.55), cy + 7 + pitch * 5, 3.5 * fz(-0.55) + 0.5, 2.2, 8), rgba(P["terra_cotta_cloth"], 0.18))
    poly(d, cam, [(cx - rx * 0.6 + rx * 0.35 * math.sin(yaw), cy + ry * 0.92), (cx + rx * 0.55 + rx * 0.35 * math.sin(yaw), cy + ry * 0.88),
                  (cx + rx * 0.4, cy + ry * 1.15), (cx - rx * 0.4, cy + ry * 1.15)], rgba(P["deep_canopy"], 0.25))


def draw_left_arm(d, cam, T, p):
    S = T(*SHOULDER_L)
    E = T(612, 650)
    Wl = T(570, 674)
    capsule(d, cam, S, E, 11, 8.5, P["bone_linen_shade"])
    board = [T(546, 604), T(600, 597), T(609, 686), T(555, 693)]
    poly(d, cam, board, P["dark_wood"])
    paper = [T(550, 612), T(597, 606), T(604, 682), T(558, 688)]
    poly(d, cam, paper, P["title_paper"])
    poly(d, cam, [T(575, 607), T(597, 606), T(604, 682), T(582, 685)], rgba(P["far_light"], 0.6))
    for i in range(6):
        y0 = 620 + i * 10
        bx = 553 + (y0 - 612) * 0.1
        poly(d, cam, [T(bx, y0), T(bx + 4, y0 - 0.5), T(bx + 4.5, y0 + 4), T(bx + 0.5, y0 + 4.5)], rgba(P["slate_cloth"], 0.8))
        line(d, cam, [T(bx + 8, y0 + 2), T(bx + 36, y0 - 1.5)], rgba(P["slab_mid"], 0.8), 0.9)
        if i < 4:
            line(d, cam, [T(bx + 0.5, y0 + 2), T(bx + 2, y0 + 4), T(bx + 5.5, y0 - 1)], P["terra_cotta_cloth"], 0.9)
    poly(d, cam, [T(562, 598), T(584, 596), T(585, 606), T(563, 608)], P["metal_light"])
    capsule(d, cam, E, Wl, 8.5, 6.5, P["linen_light"])
    capsule(d, cam, E, Wl, 3, 2.5, rgba(P["bone_linen_shade"], 0.6))
    draw_glove(d, cam, Wl, (-1.0, -0.35), 0.75, side=-1)


def draw_right_arm(d, cam, T, p, hero_layer=None):
    S = T(*SHOULDER_R)
    E, Wc = ik(S, p["Wr"])
    # forearm toward camera when the hand is near the chest: elbow hangs below
    d0 = math.hypot(Wc[0] - S[0], Wc[1] - S[1])
    fold = ease((95 - d0) / 45.0)
    if fold > 0:
        Ed = (S[0] - 9 + (Wc[0] - S[0]) * 0.15, S[1] + 60)
        E = lerp(E, Ed, fold)
    sh = lambda q_: (q_[0] + 3, q_[1] + 3)
    capsule(d, cam, sh(S), sh(E), 12, 9.5, rgba(P["deep_canopy"], 0.28))
    capsule(d, cam, sh(E), sh(Wc), 9.5, 7.5, rgba(P["deep_canopy"], 0.28))
    capsule(d, cam, S, E, 11, 8.5, P["linen_light"])
    poly(d, cam, side_strip(S, E, 11, 8.5, -1 if E[0] < S[0] else 1, 0.35), P["bone_linen_shade"])
    poly(d, cam, side_strip(S, E, 11, 8.5, 1 if E[0] < S[0] else -1, 0.2), rgba(P["warm_glint"], 0.45))
    capsule(d, cam, E, Wc, 8.5, 6.5, P["linen_light"])
    poly(d, cam, side_strip(E, Wc, 8.5, 6.5, 1, 0.35), P["bone_linen_shade"])
    cuff = (Wc[0] + (E[0] - Wc[0]) * 0.12, Wc[1] + (E[1] - Wc[1]) * 0.12)
    capsule(d, cam, cuff, Wc, 6.8, 6.0, P["glove_shade"])
    hc, hr, phase = p["hero"]
    under = p["mode"] == "under"
    side = -1 if under else 1
    if phase == "hand" and under:
        draw_cradle(d, cam, Wc, hc, "palm")
        draw_hero(d, cam, hc, hr, shadow=False)
        draw_cradle(d, cam, Wc, hc, "front")
    elif phase == "hand":
        draw_hero(d, cam, hc, hr, shadow=False)
        draw_glove(d, cam, Wc, p["u"], p["curl"], side=side)
    else:
        draw_glove(d, cam, Wc, p["u"], p["curl"], side=side)
    return E, Wc


# ---------------------------------------------------------------- light, dust, grain
SHAFT = [(150, 175), (330, 175), (780, 900), (420, 980)]


def dust(d, cam, f):
    rng = random.Random(3)
    for i in range(70):
        s, t = rng.random(), rng.random()
        ph = rng.uniform(0, 6.28)
        top = lerp(SHAFT[0], SHAFT[1], t)
        bot = lerp(SHAFT[3], SHAFT[2], t)
        s2 = (s - f * 0.0009 * (0.6 + rng.random())) % 1.0
        x, y = lerp(top, bot, s2)
        x += 4 * math.sin(f / 30.0 + ph)
        if 120 < y < 690:
            r = min(1.1 + rng.random() * 0.8, 2.4 / max(cam.k, 1) * 2) * (1 if cam.k < 3 else 0.7)
            a = 0.35 + 0.35 * math.sin(f / 9.0 + ph) ** 2
            dot(d, cam, x, y, r, rgba(P["warm_glint"], a * (0.9 if cam.k < 3 else 0.6)))


@lru_cache(maxsize=8)
def shot_fx(cam_tuple):
    cam = Cam(*cam_tuple, ss=1)
    m = Image.new("L", (W, H), 0)
    dm = ImageDraw.Draw(m)
    dm.polygon(cam.P(SHAFT), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(max(8, 26 * cam.k)))
    shaft = np.asarray(m, np.float32) / 255.0
    g = Image.new("L", (W, H), 0)
    dg = ImageDraw.Draw(g)
    lx, ly = cam.p(570, 250)
    rr = cam.s(150)
    dg.ellipse([lx - rr, ly - rr, lx + rr, ly + rr], fill=255)
    g = g.filter(ImageFilter.GaussianBlur(max(10, rr * 0.5)))
    glow = np.asarray(g, np.float32) / 255.0
    rng = np.random.default_rng(abs(hash(cam_tuple)) % (2 ** 32))
    big = Image.fromarray((rng.random((H // 16, W // 16)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    fine = Image.fromarray((rng.random((H, W)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    grain = (np.asarray(big, np.float32) / 255 - 0.5) * 0.07 + (np.asarray(fine, np.float32) / 255 - 0.5) * 0.06
    yy, xx = np.mgrid[0:H, 0:W]
    vig = 1 - 0.28 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H * 0.45) / (H / 2)) ** 2) ** 1.4
    return shaft, glow, grain, np.clip(vig, 0.55, 1).astype(np.float32)


def finish(img, cam):
    shaft, glow, grain, vig = shot_fx((cam.cx, cam.cy, cam.k))
    a = np.asarray(img, np.float32) / 255.0
    warm = np.array(P["beam_edge"], np.float32) / 255
    lamp = np.array(P["warm_glint"], np.float32) / 255
    a = 1 - (1 - a) * (1 - warm * shaft[..., None] * 0.22)
    a = 1 - (1 - a) * (1 - lamp * glow[..., None] * 0.12)
    a = a * (1 + grain[..., None]) * vig[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


# ---------------------------------------------------------------- frame
@lru_cache(maxsize=4)
def plate(cam_tuple):
    cam = Cam(*cam_tuple)
    img = Image.new("RGB", (W * SS, H * SS), P["canopy_interior"])
    d = ImageDraw.Draw(img, "RGBA")
    draw_background(d, cam)
    return img


def render_frame(f, cam=None):
    cam = cam or cam_for(f)
    img = plate((cam.cx, cam.cy, cam.k)).copy()
    d = ImageDraw.Draw(img, "RGBA")
    p = pose(f)
    T = make_T(p)
    hc, hr, phase = p["hero"]
    late = phase in ("flight",) and hc[1] + HERO_R[1] < 646
    if phase == "bin" or (phase == "flight" and not late):
        draw_hero(d, cam, hc, hr, shadow=False)
    draw_bin_front(d, cam)
    draw_neck_torso(d, cam, T, p)
    draw_head(d, cam, T, p)
    draw_left_arm(d, cam, T, p)
    draw_belt(d, cam, f)
    draw_right_arm(d, cam, T, p)
    if late:
        draw_hero(d, cam, hc, hr, shadow=False)
    dust(d, cam, f)
    draw_foreground(d, cam)
    out = img.resize((W, H), Image.LANCZOS)
    return finish(out, cam)


if __name__ == "__main__":
    import sys
    os.makedirs(os.path.join(ROOT, "build", "preview"), exist_ok=True)
    for a in sys.argv[1:]:
        f = int(a)
        render_frame(f).save(os.path.join(ROOT, "build", "preview", f"f{f:03d}.png"))
        print("saved", f)
