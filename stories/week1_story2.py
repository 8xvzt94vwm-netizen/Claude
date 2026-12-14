#!/usr/bin/env python3
"""Dr Shreeja - Week 1 Story 2: 'Things to prepare before pregnancy' checklist.
Beige + light pink palette, reuses helpers from week1_story1.py. 1080x1920, 30fps, 9.6s."""
import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import week1_story1 as S
from week1_story1 import (W, H, FPS, PLUM, PINK_D, PINK_L, CREAM, LAV, WHITE, clamp, out3, in3, back, put,
                          rrect, text_sprite, emoji, compose, FRE7, FRE6, NUN8, NUN9)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Claude/stories/week1_story2.mp4"
DUR = 9.6
BEIGE_D = (233, 214, 190); BLUSH = (250, 214, 220)

# ---- beige / light-pink background ----
g = np.zeros((H, W, 3), np.float32)
y = np.linspace(0, 1, H)[:, None, None]
g[:] = np.array((247, 236, 222), np.float32) * (1 - y) + np.array((253, 246, 240), np.float32) * y
S.BG = Image.fromarray(g.astype(np.uint8)).convert("RGBA")
bl = Image.new("RGBA", (W + 400, H + 400), (0, 0, 0, 0)); bd = ImageDraw.Draw(bl)
for (x, yy, r, c) in [(250, 520, 330, BLUSH + (170,)), (1100, 1150, 380, BEIGE_D + (170,)),
                      (350, 1700, 330, BLUSH + (130,)), (1000, 400, 260, BEIGE_D + (150,))]:
    bd.ellipse([x - r, yy - r, x + r, yy + r], fill=c)
S.BLOBS = bl.filter(ImageFilter.GaussianBlur(90))
def petal(c, w=26, h=44):
    im = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    ImageDraw.Draw(im).ellipse([w // 2, 6, w * 3 - w // 2, h * 3 - 6], fill=c); return im.resize((w, h), Image.LANCZOS)
S.SPR_P = [petal(BLUSH + (230,)), petal((240, 170, 185, 220)), petal(BEIGE_D + (235,)), petal(WHITE + (240,))]

# ---- sprites ----
TITLE = text_sprite("Things to prepare\nbefore pregnancy", FRE7(88), PLUM, spacing=6)
TITLE_ACC = text_sprite("prepare", FRE7(88), PINK_D)
CHIP = rrect(300, 74, 37, PLUM + (255,))
CHIP_FULL = compose([(CHIP, CHIP.width / 2, CHIP.height / 2 - 4),
                     (text_sprite("CHECKLIST", FRE6(36), CREAM, spacing=3), CHIP.width / 2, CHIP.height / 2 - 6)], CHIP.width, CHIP.height)

ITEMS = [("🥗", "Your nutritional health"), ("💉", "Your vaccination status"), ("💪", "Your physical fitness"),
         ("🧘", "Your mental well-being"), ("🩺", "Your medical check-up")]
RW, RH = 900, 150
ROW = rrect(RW, RH, 44, (255, 252, 248, 255))
GHOST = rrect(RW, RH, 44, (255, 252, 248, 255), shadow=False)
GHOST.putalpha(GHOST.split()[3].point(lambda v: int(v * .42)))
ROW_Y = [560 + i * 182 for i in range(5)]
T0 = [0.7 + i * 0.95 for i in range(5)]

DISC = Image.new("RGBA", (330, 330), (0, 0, 0, 0)); ImageDraw.Draw(DISC).ellipse([6, 6, 324, 324], fill=BLUSH + (255,))
DISC = DISC.resize((110, 110), Image.LANCZOS)
ICON = [compose([(DISC, 70, 70), (emoji(e, 62), 70, 70)], 140, 140) for e, _ in ITEMS]
LABEL = [text_sprite(t, FRE6(50), PLUM, align="left") for _, t in ITEMS]
EMPTY_BOX = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
ImageDraw.Draw(EMPTY_BOX).ellipse([12, 12, 228, 228], outline=BEIGE_D + (255,), width=18)
EMPTY_BOX = EMPTY_BOX.resize((80, 80), Image.LANCZOS)
def check_sprite(p):
    """filled pink circle with a check drawn progressively (p 0..1)"""
    S4 = 4; im = Image.new("RGBA", (80 * S4, 80 * S4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([4 * S4, 4 * S4, 76 * S4, 76 * S4], fill=PINK_D + (255,))
    pts = [(22, 42), (34, 54), (58, 28)]; segs = [(pts[0], pts[1]), (pts[1], pts[2])]
    tot = 12 * 1.414 + 24 * 1.414; run = clamp(p) * tot
    for (a, b) in segs:
        L = math.dist(a, b); k = clamp(run / L); run -= L
        if k <= 0: break
        e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
        d.line([a[0] * S4, a[1] * S4, e[0] * S4, e[1] * S4], fill=WHITE, width=9 * S4)
        d.ellipse([(e[0] - 4.5) * S4, (e[1] - 4.5) * S4, (e[0] + 4.5) * S4, (e[1] + 4.5) * S4], fill=WHITE)
        d.ellipse([(a[0] - 4.5) * S4, (a[1] - 4.5) * S4, (a[0] + 4.5) * S4, (a[1] + 4.5) * S4], fill=WHITE)
    return im.resize((80, 80), Image.LANCZOS)
CHECKS = [check_sprite(i / 8) for i in range(9)]

CL_W, CL_H = 900, 310
CL = rrect(CL_W, CL_H, 46, PLUM + (255,))
def closing_sprite():
    im = CL.copy(); d = ImageDraw.Draw(im); f = FRE7(58)
    lines = [[("Preparing for a baby", CREAM)], [("begins with ", CREAM), ("preparing", PINK_L)], [("yourself.", PINK_L)]]
    y0 = 40 + 52
    for ln in lines:
        wt = sum(d.textlength(s, font=f) for s, _ in ln); x = 40 + (CL_W - wt) / 2
        for s, col in ln: d.text((x, y0), s, font=f, fill=col); x += d.textlength(s, font=f)
        y0 += 72
    return im
CL_FULL = closing_sprite()
HEART = emoji("🤍", 84)
SPARK = emoji("✨", 70)

T_CL = 6.1

def frame(t):
    c = Image.new("RGBA", (W, H)); S.draw_bg(c, t)
    # title + chip (present from frame 0)
    x = clamp(t / .5); sc = .92 + .08 * back(x, 1.6)
    put(c, CHIP_FULL, W / 2, 235, sc, 1)
    put(c, TITLE, W / 2, 370, sc, 1)
    # tiny swaying sparkle by the title
    put(c, SPARK, W / 2 + 430, 330, 1 + .08 * math.sin(t * 4), 1, rot=12 * math.sin(t * 2.5))
    # rows
    for i in range(5):
        cy = ROW_Y[i]; t0 = T0[i]
        put(c, GHOST, W / 2, cy)  # placeholder row visible from frame 0
        put(c, EMPTY_BOX, 905, cy, 1, .9 if t < t0 + .5 else 0)
        u = t - t0
        if u < 0: continue
        s = .85 + .15 * back(u / .4, 2.0); a = clamp(u * 5)
        off = 90 * (1 - out3(u / .45))
        put(c, ROW, W / 2 + off, cy - 3, s, a)
        put(c, ICON[i], 150 + off, cy, (.5 + .5 * back((u - .08) / .4, 2.6)), a, rot=(8 * math.sin(t * 3 + i)) * clamp(u - .5))
        lbl = LABEL[i]
        put(c, lbl, 215 + lbl.width / 2 + off * 1.3 + 0, cy - 2, 1, clamp((u - .1) * 4))
        ck = int(clamp((u - .45) / .3) * 8)
        if u > .45:
            pulse = 1 + .22 * math.exp(-(u - .75) * 9) * (1 if u > .75 else 0)
            put(c, CHECKS[ck], 905, cy, pulse, 1)
    # connector dots progress below rows? -> closing card
    u = t - T_CL
    if u >= -.02:
        # fade rows slightly
        s = .6 + .4 * back(u / .5, 1.9); a = clamp(u * 4)
        put(c, CL_FULL, W / 2, 1540 + 4 * math.sin(t * 2.2), s, a)
        put(c, HEART, W / 2 + 395, 1395, (1 + .12 * math.sin(t * 6)) * s, a, rot=10 * math.sin(t * 2))
    return c.convert("RGB")

def synth():
    SR = 44100; n = int(SR * DUR); y = np.zeros(n, np.float32)
    def add(t0, sig):
        i = int(t0 * SR); y[i:i + len(sig)] += sig[:max(0, n - i)]
    def chirp(f0, f1, d, g=.5):
        tt = np.linspace(0, d, int(SR * d), endpoint=False)
        ph = 2 * np.pi * (f0 * tt + (f1 - f0) * tt ** 2 / (2 * d))
        return (np.sin(ph) * np.exp(-tt * 19 / d) * np.minimum(1, tt * 800) * g).astype(np.float32)
    add(0.0, chirp(900, 1500, .12, .3))
    for t0 in T0:
        add(t0, chirp(1250, 560, .075)); add(t0 + .5, chirp(2200, 1400, .05, .5)); add(t0 + .6, chirp(1600, 2400, .08, .3))
    add(T_CL, chirp(1250, 560, .09)); add(T_CL + .12, chirp(700, 1500, .35, .4))
    return (np.clip(y * .9, -1, 1) * 32767).astype(np.int16)

if __name__ == "__main__":
    aud = "/home/user/Claude/stories/_audio2.wav"
    with wave.open(aud, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(synth().tobytes())
    if len(sys.argv) > 2 and sys.argv[2] == "prev":
        ts = (0, .9, 2.0, 3.5, 5.4, 6.3, 7.5, 9.5)
        sh = Image.new("RGB", (len(ts) * 360, 640))
        for i, tt in enumerate(ts): sh.paste(frame(tt).resize((360, 640)), (i * 360, 0))
        sh.save("/home/user/Claude/stories/_sheet2.jpg"); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", aud, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT],
                         stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", OUT)
