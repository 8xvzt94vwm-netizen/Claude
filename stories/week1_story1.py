#!/usr/bin/env python3
"""Dr Shreeja - Week 1 Story 1: 'How prepared are you?' poll + reveal.
1080x1920, 30fps, 9.6s, house palette/fonts. Poll space (y ~1080-1480) is kept clear."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SK = "/home/user/Claude/.claude/skills/shreejaedit/assets/fonts/"
OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Claude/stories/week1_story1.mp4"
W, H, FPS, DUR = 1080, 1920, 30, 9.6
CREAM=(251,247,242); PLUM=(59,36,66); PINK_D=(224,98,126); PINK=(239,139,156)
PINK_L=(255,199,212); LAV=(182,162,219); WHITE=(255,255,255); SHADOW=(38,16,42)

def F(n, s): return ImageFont.truetype(SK + n, s)
FRE7 = lambda s: F("fredoka-latin-700-normal.ttf", s)
FRE6 = lambda s: F("fredoka-latin-600-normal.ttf", s)
NUN9 = lambda s: F("nunito-latin-900-normal.ttf", s)
NUN8 = lambda s: F("nunito-latin-800-normal.ttf", s)
EMO = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)

# ---------- easing ----------
def clamp(x): return max(0.0, min(1.0, x))
def out3(x): x = clamp(x); return 1 - (1 - x) ** 3
def in3(x): x = clamp(x); return x ** 3
def back(x, s=1.9): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def inout(x): x = clamp(x); return 3 * x * x - 2 * x ** 3

# ---------- sprites ----------
def shadow_of(img, blur=15, off=9, alpha=0.30):
    a = img.split()[3].point(lambda v: int(v * alpha))
    sh = Image.new("RGBA", img.size, SHADOW + (0,)); sh.putalpha(a)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", (img.width, img.height + off), (0, 0, 0, 0))
    out.alpha_composite(sh, (0, off)); out.alpha_composite(img, (0, 0))
    return out

def rrect(w, h, r, fill, shadow=True, pad=40):
    S = 3
    im = Image.new("RGBA", ((w + 2 * pad) * S, (h + 2 * pad) * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([pad * S, pad * S, (pad + w) * S, (pad + h) * S], r * S, fill=fill)
    im = im.resize((w + 2 * pad, h + 2 * pad), Image.LANCZOS)
    return shadow_of(im) if shadow else im

def text_sprite(t, font, fill, stroke=0, stroke_fill=PLUM, shadow=False, spacing=0, align="center"):
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    bb = d.multiline_textbbox((0, 0), t, font=font, stroke_width=stroke, spacing=spacing, align=align)
    p = 24
    im = Image.new("RGBA", (int(bb[2] - bb[0] + 2 * p), int(bb[3] - bb[1] + 2 * p)), (0, 0, 0, 0))
    ImageDraw.Draw(im).multiline_text((p - bb[0], p - bb[1]), t, font=font, fill=fill, stroke_width=stroke,
                                      stroke_fill=stroke_fill, spacing=spacing, align=align)
    return shadow_of(im, 12, 8, 0.45) if shadow else im

def emoji(ch, size):
    im = Image.new("RGBA", (136, 128), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((0, 0), ch, font=EMO, embedded_color=True)
    im = im.crop(im.getbbox())
    return im.resize((int(im.width * size / im.height), size), Image.LANCZOS)

def compose(parts, w, h):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for spr, cx, cy in parts:
        im.alpha_composite(spr, (int(cx - spr.width / 2), int(cy - spr.height / 2)))
    return im

# ---------- drawing onto frame ----------
def put(canvas, spr, cx, cy, scale=1.0, alpha=1.0, sy=None, rot=0):
    if alpha <= 0.003 or scale <= 0.01: return
    sx = scale; sy = scale if sy is None else sy
    w, h = max(1, int(spr.width * sx)), max(1, int(spr.height * sy))
    s = spr.resize((w, h), Image.BILINEAR) if (w, h) != spr.size else spr
    if rot: s = s.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1: s = s.copy(); s.putalpha(s.split()[3].point(lambda v: int(v * alpha)))
    canvas.alpha_composite(s, (int(cx - s.width / 2), int(cy - s.height / 2))) if (
        cx - s.width / 2 >= 0 and cy - s.height / 2 >= 0) else paste_clip(canvas, s, cx, cy)

def paste_clip(canvas, s, cx, cy):
    x, y = int(cx - s.width / 2), int(cy - s.height / 2)
    x0, y0 = max(0, -x), max(0, -y)
    if x0 >= s.width or y0 >= s.height: return
    canvas.alpha_composite(s.crop((x0, y0, s.width, s.height)), (max(0, x), max(0, y)))

def pop(t, t0, d=0.3):  # entrance scale/alpha
    x = (t - t0) / d
    return (0.45 + 0.55 * back(x), clamp(x * 3)) if x > 0 else (0, 0)

def life(t, t0, t1, d=0.3, dout=0.22):
    """pop in at t0, ease out at t1 -> (scale, alpha)"""
    if t < t0: return 0, 0
    s, a = pop(t, t0, d)
    if t > t1:
        x = in3((t - t1) / dout); s *= 1 - 0.18 * x; a *= 1 - x
    return s, a

# ---------- background ----------
def make_bg():
    g = np.zeros((H, W, 3), np.float32)
    top, bot = np.array((255, 214, 224), np.float32), np.array((253, 240, 238), np.float32)
    y = np.linspace(0, 1, H)[:, None, None]
    g[:] = top * (1 - y) + bot * y
    return Image.fromarray(g.astype(np.uint8)).convert("RGBA")
BG = make_bg()
BLOBS = Image.new("RGBA", (W + 400, H + 400), (0, 0, 0, 0))
bd = ImageDraw.Draw(BLOBS)
for (x, y, r, c) in [(250, 500, 330, PINK_L + (150,)), (1100, 1100, 380, LAV + (90,)),
                     (350, 1650, 330, PINK + (90,)), (1000, 380, 260, PINK_L + (150,))]:
    bd.ellipse([x - r, y - r, x + r, y + r], fill=c)
BLOBS = BLOBS.filter(ImageFilter.GaussianBlur(90))

random.seed(7)
def petal(c, w=26, h=44):
    im = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([w // 2, 6, w * 3 - w // 2, h * 3 - 6], fill=c)
    return im.resize((w, h), Image.LANCZOS)
SPR_P = [petal(PINK_D + (200,)), petal(PINK + (210,)), petal(LAV + (210,)), petal(WHITE + (230,))]
HEART = emoji("💗", 46)
PARTS = [dict(x=random.uniform(0, W), ph=random.uniform(0, 10), sp=random.uniform(55, 120),
              k=random.randrange(len(SPR_P)), heart=(i % 5 == 0), sw=random.uniform(20, 60),
              sc=random.uniform(.7, 1.3), rs=random.uniform(-90, 90)) for i in range(26)]

def draw_bg(c, t, flurry=0):
    c.alpha_composite(BG)
    ox, oy = int(-200 + 40 * math.sin(t * .7)), int(-200 + 30 * math.cos(t * .5))
    c.alpha_composite(BLOBS.crop((-ox, -oy, -ox + W, -oy + H)))
    for p in PARTS:
        sp = p["sp"] * (1 + flurry)
        y = H + 60 - ((t * sp + p["ph"] * 180) % (H + 160))
        x = p["x"] + p["sw"] * math.sin(t * 1.3 + p["ph"])
        spr = HEART if p["heart"] else SPR_P[p["k"]]
        put(c, spr, x, y, p["sc"] * (.6 if p["heart"] else 1), .85, rot=(t * p["rs"]) % 360 if not p["heart"] else 0)

# ---------- static sprites ----------
TITLE = text_sprite("How prepared\nare you?", FRE7(112), WHITE, 11, PLUM, True, spacing=2)
TITLE_E = emoji("🌸", 110)
Q_CARD = rrect(900, 330, 46, CREAM + (250,))
Q_LABEL = text_sprite("QUICK POLL", NUN8(34), PINK_D, spacing=3)
Q_TEXT = text_sprite("When should\npregnancy preparation\nbegin?", FRE6(58), PLUM, spacing=8)
Q_CARD_FULL = compose([(Q_CARD, Q_CARD.width / 2, Q_CARD.height / 2 - 4),
                       (Q_LABEL, Q_CARD.width / 2, 100), (Q_TEXT, Q_CARD.width / 2, 245)],
                      Q_CARD.width, Q_CARD.height)

# calendar
CW, CH = 300, 250
CAL = rrect(CW, CH, 34, CREAM + (255,))
cd = ImageDraw.Draw(CAL)
cd.rounded_rectangle([40, 40, 40 + CW, 40 + 74], 34, fill=PINK_D)
cd.rectangle([40, 80, 40 + CW, 114], fill=PINK_D)
for gx in range(4):
    for gy in range(3):
        cd.rounded_rectangle([40 + 24 + gx * 68, 40 + 134 + gy * 36, 40 + 24 + gx * 68 + 52, 40 + 134 + gy * 36 + 24],
                             8, fill=(236, 222, 228))
for rx in (110, 270):
    cd.rounded_rectangle([rx - 8, 18, rx + 8, 62], 8, fill=PLUM)
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG"]
MSPR = [text_sprite(m, FRE7(52), WHITE) for m in MONTHS]
QMARK = text_sprite("?", FRE7(110), PINK_D)
def draw_calendar(c, t, cx, cy, sc, al):
    if al <= 0: return
    put(c, CAL, cx, cy, sc, al)
    # flipping month label
    f = t * 2.2; i = int(f); ph = f - i
    sy = abs(math.cos(math.pi * ph)) if ph < .5 else abs(math.cos(math.pi * (ph - .5) * 1.0 + math.pi / 2))
    sy = max(.08, min(1, abs(math.cos(math.pi * ph))))
    put(c, MSPR[i % len(MSPR)], cx + (0) * sc, cy - (CH / 2 - 58) * sc + 0, sc, al, sy=sc * sy)
    # pulsing question mark in the grid
    put(c, QMARK, cx, cy + 42 * sc, sc * (1 + .08 * math.sin(t * 5)), al * .95)

# reveal sprites
CHIP = rrect(330, 82, 41, PINK_D + (255,))
CHIP_T = text_sprite("THE ANSWER", FRE6(40), WHITE, spacing=2)
CHIP_FULL = compose([(CHIP, CHIP.width / 2, CHIP.height / 2 - 4), (CHIP_T, CHIP.width / 2, CHIP.height / 2 - 6)], CHIP.width, CHIP.height)

STAT = rrect(900, 330, 46, CREAM + (250,))
STAT_L = text_sprite("START AT LEAST", NUN8(36), PINK_D, spacing=3)
NUMS = [text_sprite(str(n), FRE7(210), PLUM) for n in (1, 2, 3)]
STAT_M = text_sprite("months", FRE7(112), PINK_D)
STAT_E = emoji("🌸", 96)
STAT_MS = text_sprite("month", FRE7(112), PINK_D)
STAT_BASE = compose([(STAT, STAT.width / 2, STAT.height / 2 - 4), (STAT_L, STAT.width / 2, 92)], STAT.width, STAT.height)

TL_Y = 800
TL_X = [170, 420, 670]
TL_END = 910
NODE = rrect(110, 110, 55, CREAM + (255,))
NODE_TXT = [text_sprite(f"Month {i}", NUN9(32), PLUM) for i in (1, 2, 3)]
NODE_NUM = [text_sprite(str(i), FRE7(56), PINK_D) for i in (1, 2, 3)]
GOAL = rrect(150, 150, 75, PINK_D + (255,))
GOAL_E = emoji("🤰", 84)
GOAL_T = text_sprite("Trying", NUN9(32), PLUM)

MAIN_W, MAIN_H = 900, 360
MAIN = rrect(MAIN_W, MAIN_H, 46, CREAM + (250,))
def main_sprite():
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    f = NUN9(58)
    lines = [[("Ideally, ", PLUM), ("start preparing", PLUM)],
             [("at least ", PLUM), ("3 months", PINK_D), (" before", PLUM)],
             [("trying.", PLUM)]]
    im = MAIN.copy()
    dr = ImageDraw.Draw(im)
    y = 40 + 64
    for ln in lines:
        wtot = sum(dr.textlength(s, font=f) for s, _ in ln)
        x = 40 + (MAIN_W - wtot) / 2
        for s, col in ln:
            dr.text((x, y), s, font=f, fill=col); x += dr.textlength(s, font=f)
        y += 78
    return im
MAIN_FULL = main_sprite()

STK = rrect(900, 170, 46, PINK_D + (255,))
STK_T = text_sprite("Some preparations may\nneed even longer.", FRE7(52), WHITE, spacing=6)
STK_FULL = compose([(STK, STK.width / 2, STK.height / 2 - 4), (STK_T, STK.width / 2, STK.height / 2 - 6)], STK.width, STK.height)
INF = emoji("⏳", 76)

# ---------- frame ----------
T_WIPE = 4.9
def frame(t):
    c = Image.new("RGBA", (W, H))
    # ----- phase A: poll -----
    A_END = 4.75
    fl = 0
    if t < T_WIPE + .6:
        draw_bg(c, t)
    else:
        draw_bg(c, t)
    if t < A_END + .3:
        def settle(d, delay=0):
            x = clamp((t - delay) / d)
            sc, al = 0.9 + 0.1 * back(x, 1.6), 1.0
            if t > A_END:
                e = in3((t - A_END) / .22); sc *= 1 - .18 * e; al = 1 - e
            return sc, al
        s, a = settle(.5)
        put(c, TITLE, W / 2, 330, s, a)
        put(c, TITLE_E, W / 2 + 440, 225, s * (1 + .06 * math.sin(t * 4)), a, rot=8 * math.sin(t * 3))
        s, a = settle(.5, .1)
        put(c, Q_CARD_FULL, W / 2, 665 + 5 * math.sin(t * 2.2), s, a)
        s, a = settle(.5, .2)
        draw_calendar(c, t, W / 2, 990, .88 * s, a)
    # ----- wipe -----
    dr = ImageDraw.Draw(c)
    for i, col in enumerate((PINK_D, PINK)):
        t0 = T_WIPE + i * .05
        for side in (0, 1):
            x0 = side * (W // 2)
            if t < t0: continue
            if t < t0 + .19:
                top, bot = 0, H * out3((t - t0) / .19)
            else:
                te = t - (t0 + .19) - .12 - .06 * side
                top, bot = (H * in3(te / .26) if te > 0 else 0), H
            if top < H and bot > top:
                dr.rectangle([x0 - 1, int(top), x0 + W // 2 + 1, int(bot)], fill=col + (255,))
    # ----- phase B: reveal -----
    B0 = 5.25
    if t >= B0:
        u = t - B0
        s, a = life(t, B0, 99, .28); put(c, CHIP_FULL, W / 2, 215, s, a)
        # stat card
        s, a = life(t, B0 + .1, 99, .34)
        if a > 0:
            base = STAT_BASE.copy()
            k = int(clamp((t - (B0 + .35)) / .9) * 3 - 1e-6) if t > B0 + .35 else -1
            if k >= 0:
                n = NUMS[k]
                pulse = 1 + .12 * math.exp(-((t - (B0 + .35) - (k * .3)) % 9) * 0) * 0
                base.alpha_composite(n, (int(250 - n.width / 2) + 40, int(205 - n.height / 2) + 0))
            base.alpha_composite(STAT_MS if k == 0 else STAT_M, (int(610 - STAT_M.width / 2), int(222 - STAT_M.height / 2) + 6))
            put(c, base, W / 2, 485, s, a)
            put(c, STAT_E, W / 2 + 385, 360, s * (1 + .08 * math.sin(t * 4)), a * (1 if k >= 2 else .0), rot=10 * math.sin(t * 3))
        # timeline
        tl_a = clamp((t - (B0 + .7)) / .3)
        if tl_a > 0:
            d = ImageDraw.Draw(c)
            x0, x1 = TL_X[0], TL_END
            d.rounded_rectangle([x0, TL_Y - 7, x1, TL_Y + 7], 7, fill=(236, 222, 228, int(255 * tl_a)))
            prog = inout((t - (B0 + .9)) / 1.55)
            xe = x0 + (x1 - x0) * prog
            d.rounded_rectangle([x0, TL_Y - 8, max(x0 + 2, xe), TL_Y + 8], 8, fill=PINK_D + (255,))
            for i, x in enumerate(TL_X):
                tn = B0 + .85 + i * .5
                s, a = pop(t, tn, .32)
                if a <= 0: continue
                put(c, NODE, x, TL_Y, s * .85, a)
                put(c, NODE_NUM[i], x, TL_Y - 2, s * .85, a)
                put(c, NODE_TXT[i], x, TL_Y + 82 - 30 * (1 - out3((t - tn) / .35)), 1, a)
            tg = B0 + .85 + 3 * .5
            s, a = pop(t, tg, .36)
            if a > 0:
                put(c, GOAL, TL_END - 10, TL_Y, s * .8, a)
                put(c, GOAL_E, TL_END - 10, TL_Y - 2, s * .8, a)
                put(c, GOAL_T, TL_END - 10, TL_Y + 92, 1, a)
        # main text card (below poll-free? no poll here, reveal frame)
        s, a = life(t, B0 + 2.0, 99, .36)
        put(c, MAIN_FULL, W / 2, 1240, s, a)
        # sticker
        s, a = life(t, B0 + 3.2, 99, .36)
        if a > 0:
            put(c, STK_FULL, W / 2, 1555, s, a)
            put(c, INF, W / 2 + 395, 1470, s * (1 + .05 * math.sin(t * 5)), a, rot=14 * math.sin(t * 2.5))
    return c.convert("RGB")

# ---------- audio ----------
SR = 44100
def synth():
    n = int(SR * DUR); y = np.zeros(n, np.float32)
    def add(t0, sig):
        i = int(t0 * SR); y[i:i + len(sig)] += sig[:max(0, n - i)]
    def chirp(f0, f1, d, g=.5):
        tt = np.linspace(0, d, int(SR * d), endpoint=False)
        ph = 2 * np.pi * (f0 * tt + (f1 - f0) * tt ** 2 / (2 * d))
        return (np.sin(ph) * np.exp(-tt * 38 / d * .5) * np.minimum(1, tt * 800) * g).astype(np.float32)
    def whoosh(d=.42, g=.35):
        rng = np.random.default_rng(1)
        x = rng.standard_normal(int(SR * d)).astype(np.float32)
        k = np.ones(40) / 40; x = np.convolve(x, k, "same")
        e = np.sin(np.linspace(0, np.pi, len(x))) ** 2
        return x * e * g * 2.2
    pops = [0.25, 5.35, 5.25 + .1, 5.25 + 2.0, 5.25 + 3.2]
    for p in pops: add(p, chirp(1250, 560, .075))
    add(0.0, chirp(900, 1500, .12, .25))
    add(T_WIPE - .26 + .3, whoosh())
    for i in range(3): add(5.25 + .85 + i * .5, chirp(2200, 1400, .045, .45))
    add(5.25 + .85 + 1.5, chirp(1500, 2500, .15, .35))
    for k in range(int(4.5 * 2.2)): add(k / 2.2 + .0, chirp(1800, 900, .03, .25))  # calendar flips
    # count-up ticks
    for k in range(3): add(5.25 + .35 + k * .3, chirp(1600 + 300 * k, 1300 + 300 * k, .06, .4))
    y = np.clip(y * .8, -1, 1)
    return (y * 32767).astype(np.int16)

if __name__ == "__main__":
    aud = "/home/user/Claude/stories/_audio.wav"
    with wave.open(aud, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(synth().tobytes())
    if len(sys.argv) > 2 and sys.argv[2] == "prev":
        for tt in (0, .6, 2.5, 4.4, 5.05, 5.8, 6.9, 7.6, 8.6, 9.5):
            frame(tt).save(f"/home/user/Claude/stories/_prev_{tt}.jpg", quality=88)
        sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", aud, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                          "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", OUT)
