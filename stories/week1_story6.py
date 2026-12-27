#!/usr/bin/env python3
"""Dr Shreeja - Week 1 Story 6 (closing note, 14 s): 'Dear future parents,...'
Ivory / dusty rose / terracotta / sage, serif text reveals, a flower that blooms while the message is written.
No empty first frame: flower bud, sprigs, background and the first words are visible from frame 0."""
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
import week1_story1 as S
import week1_story4 as M
from week1_story4 import (W, H, FPS, clamp, out3, in3, back, inout, put, shadow_of, draw2x, hand, serif, runs_sprite, reveal,
                          draw_bg, SPARK4, PAPER, IVORY2, ROSE, ROSE_L, ROSE_D, TERRA, SAGE, SAGE_D, COCOA, lerp, leaf_poly)

OUT = "/home/user/Claude/stories/week1_story6.mp4"
DUR = 14.0

# ---------------- flower ----------------
FW, FH = 560, 720
def petal_poly(cx, cy, ang, L, Wd, n=16):
    pts = []
    for i in range(n + 1):
        u = i / n; pts.append((u * L, Wd * math.sin(math.pi * u ** .8) ** 1.0))
    for i in range(n, -1, -1):
        u = i / n; pts.append((u * L, -Wd * math.sin(math.pi * u ** .8)))
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]

def draw_flower(t, bloom, sway=0.0):
    S2 = 2; im = Image.new("RGBA", (FW * S2, FH * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    base = (FW / 2 * S2, (FH - 20) * S2); hx, hy = FW / 2 + 22 * sway, 250    # flower head position
    # stem (quadratic curve)
    pts = []
    for i in range(41):
        u = i / 40; x = lerp(FW / 2, hx, u ** 1.6) + 26 * math.sin(u * math.pi) * (1 - u); y = lerp(FH - 20, hy, u)
        pts.append((x * S2, y * S2))
    d.line(pts, fill=SAGE_D + (255,), width=9 * S2, joint="curve")
    # leaves
    g = out3(bloom * 1.6)
    for (u, side, L) in ((.35, -1, 150), (.55, 1, 128)):
        x, y = pts[int(u * 40)]; ang = math.radians(-35 if side > 0 else -145) + .06 * math.sin(t * 1.5 + u * 5)
        d.polygon(leaf_poly(x, y, ang, L * S2 * g, 34 * S2 * g), fill=SAGE + (255,))
        d.line([x, y, x + math.cos(ang) * L * S2 * g * .85, y + math.sin(ang) * L * S2 * g * .85], fill=SAGE_D + (170,), width=3 * S2)
    # bloom: back layer, front layer, centre
    cx, cy = hx * S2, hy * S2; open_ = inout(bloom)
    for layer, (n, off, L, Wd, col, edge) in enumerate([(9, 0.0, 150, 56, ROSE, ROSE_D), (9, math.pi / 9, 128, 50, ROSE_L, ROSE)]):
        for k in range(n):
            a = -math.pi / 2 + off + k * 2 * math.pi / n
            spread = lerp(0.0, 1.0, open_)                      # closed bud -> open flower
            # closed: petals point up (narrow cone); open: radial
            aa = lerp(-math.pi / 2 + (a + math.pi / 2) * .12, a, spread)
            Ls = L * (.55 + .45 * open_) * S2; Ws = Wd * (.55 + .45 * open_) * S2
            poly = petal_poly(cx, cy, aa, Ls, Ws)
            d.polygon(poly, fill=col + (255,), outline=edge + (255,))
            d.line([cx, cy, cx + math.cos(aa) * Ls * .8, cy + math.sin(aa) * Ls * .8], fill=edge + (110,), width=2 * S2)
    r = 30 * S2 * (.7 + .3 * open_)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=TERRA + (255,), outline=(160, 94, 72, 255), width=3 * S2)
    for q in range(8):
        a = q * math.pi / 4 + t * .2; rr = r * .55
        d.ellipse([cx + math.cos(a) * rr - 4 * S2, cy + math.sin(a) * rr - 4 * S2, cx + math.cos(a) * rr + 4 * S2, cy + math.sin(a) * rr + 4 * S2], fill=(238, 196, 150, 255))
    return im.resize((FW, FH), Image.LANCZOS)

# ---------------- medallion icons ----------------
MED = M.MED
def icon_heart(t, p):
    s = draw2x(190, 190, lambda d, S2: None)
    S2 = 2; im = Image.new("RGBA", (190 * S2, 190 * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA"); beat = 1 + .1 * max(0, math.sin(t * 7.8)) ** 4
    cx, cy = 95 * S2, 96 * S2; pts = []
    for i in range(73):
        a = i / 72 * 2 * math.pi; x = 16 * math.sin(a) ** 3; y = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((cx + x * 3.7 * S2 * beat, cy + y * 3.7 * S2 * beat - 2 * S2))
    d.polygon(pts, fill=ROSE_D + (255,))
    ex = [(-62, 0), (-34, 0), (-22, -24), (-6, 26), (8, -8), (18, 0), (62, 0)]
    pl = [(cx + x * S2, cy + 6 * S2 + y * S2) for x, y in ex]; n = max(2, int(len(pl) * clamp(p * 1.4)))
    d.line(pl[:n], fill=(255, 255, 255, 255), width=5 * S2, joint="curve")
    return im.resize((190, 190), Image.LANCZOS)
def icon_sprout(t, p):
    S2 = 2; im = Image.new("RGBA", (190 * S2, 190 * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA"); g = out3(p)
    d.pieslice([40 * S2, 120 * S2, 150 * S2, 190 * S2], 180, 360, fill=(190, 150, 120, 255))
    top = 122 - 62 * g; sw = 4 * math.sin(t * 2)
    d.line([95 * S2, 124 * S2, (95 + sw) * S2, top * S2], fill=SAGE_D + (255,), width=7 * S2)
    for side in (-1, 1):
        ang = math.radians(-30 if side > 0 else -150)
        d.polygon(leaf_poly((95 + sw) * S2, (top + 8) * S2, ang, 56 * S2 * g, 20 * S2 * g), fill=SAGE + (255,), outline=SAGE_D + (255,))
    return im.resize((190, 190), Image.LANCZOS)
def icon_talk(t, p):
    S2 = 2; im = Image.new("RGBA", (190 * S2, 190 * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA")
    b1 = 3 * math.sin(t * 2.4); b2 = 3 * math.sin(t * 2.4 + 2)
    d.rounded_rectangle([28 * S2, (46 + b1) * S2, 120 * S2, (108 + b1) * S2], 24 * S2, fill=TERRA + (255,))
    d.polygon([(48 * S2, (104 + b1) * S2), (44 * S2, (130 + b1) * S2), (72 * S2, (108 + b1) * S2)], fill=TERRA + (255,))
    d.rounded_rectangle([72 * S2, (80 + b2) * S2, 164 * S2, (140 + b2) * S2], 24 * S2, fill=SAGE + (255,), outline=PAPER + (255,), width=4 * S2)
    d.polygon([(144 * S2, (136 + b2) * S2, ), (150 * S2, (160 + b2) * S2), (122 * S2, (140 + b2) * S2)], fill=SAGE + (255,))
    for k in range(3):
        r = (4 + 2.2 * max(0, math.sin(t * 5 - k * .8))) * S2
        d.ellipse([(52 + k * 20) * S2 - r, (77 + b1) * S2 - r, (52 + k * 20) * S2 + r, (77 + b1) * S2 + r], fill=(255, 255, 255, 255))
    d.ellipse([112 * S2 - 8 * S2, (110 + b2) * S2 - 8 * S2, 112 * S2 + 8 * S2, (110 + b2) * S2 + 8 * S2], fill=(255, 255, 255, 0))
    hs = 12 * S2; hx, hy = 118 * S2, (110 + b2) * S2
    d.polygon([(hx + 16 * math.sin(a) ** 3 * .9 * S2, hy - (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) * .9 * S2)
               for a in np.linspace(0, 2 * math.pi, 40)], fill=(255, 255, 255, 255))
    return im.resize((190, 190), Image.LANCZOS)
ICONS = [icon_heart, icon_sprout, icon_talk]
MED_X = [215, 540, 865]; MED_T = [5.7, 6.9, 8.3]; MED_Y = 1135

# ---------------- text ----------------
GREET = runs_sprite([("Dear future parents,", TERRA)], hand(124, 700))
L1 = [runs_sprite([("You don't have to have", COCOA)], hand(106, 600)),
      runs_sprite([("everything figured out.", COCOA)], hand(106, 600))]
L2 = [runs_sprite([("But understanding", COCOA)], hand(100, 600)),
      runs_sprite([("your health", ROSE_D), (", preparing", COCOA)], hand(100, 600)),
      runs_sprite([("your body", SAGE_D), (" and having", COCOA)], hand(100, 600)),
      runs_sprite([("honest conversations with", COCOA)], hand(100, 600)),
      runs_sprite([("your partner", TERRA), (" is a", COCOA)], hand(100, 600)),
      runs_sprite([("beautiful place to begin.", TERRA)], hand(100, 700))]
L2_T0 = [4.55, 5.35, 6.2, 7.05, 7.95, 8.9]; L2_D = [.8, .85, .85, .9, .9, 1.1]

def fade(t, t0, t1, d=.5): return clamp((t - t0) / .25) * (1 - in3((t - t1) / d))

def frame(t):
    c = Image.new("RGBA", (W, H)); draw_bg(c, t)
    # ---- phase 1 text ----
    a1 = 1 - in3((t - 4.0) / .5); dy1 = -30 * in3((t - 4.0) / .5)
    if a1 > 0:
        sp = reveal(GREET, clamp((t + .55) / 1.5), 90)       # already ~35% written on frame 0
        if sp is not None: put(c, sp, W / 2, 380 + dy1, 1, a1)
        for i, ln in enumerate(L1):
            sp = reveal(ln, clamp((t - 1.5 - i * 1.0) / 1.0), 90)
            if sp is not None: put(c, sp, W / 2, 540 + i * 125 + dy1, 1, a1)
    # ---- flower: big centre -> small bottom ----
    mv = inout((t - 4.0) / 1.0)
    bloom = clamp((t - .05) / 4.0) if t < 4.0 else clamp(.97 + (t - 4.0) * .03)
    fy = lerp(1230, 1530, mv); fs = lerp(1.18, .6, mv)
    fimg = draw_flower(t, clamp((t + .3) / 4.2), math.sin(t * 1.1))
    put(c, fimg, W / 2, fy, fs * (.94 + .06 * back(clamp(t / .6), 1.5)), 1, rot=1.6 * math.sin(t * .9))
    if t > 3.2 and t < 5.0:      # petals drifting off as it opens
        for q in range(7):
            ph = ((t - 3.2) * .5 + q * .13) % 1
            put(c, M.LEAF, 470 + q * 55 + 30 * math.sin(t * 2 + q), 1000 - 20 + 320 * ph, .9, (1 - ph) * .8, rot=(t * 70 + q * 40) % 360)
    # ---- phase 2 text ----
    for i, ln in enumerate(L2):
        sp = reveal(ln, clamp((t - L2_T0[i]) / L2_D[i]), 90)
        if sp is not None: put(c, sp, W / 2, 330 + i * 108, 1, 1)
    # ---- medallions ----
    xs = MED_X
    if t > 5.5:
        d = ImageDraw.Draw(c, "RGBA"); kk = clamp((t - 9.9) / 1.2)
        d.line([xs[0] + 100, MED_Y, lerp(xs[0] + 100, xs[2] - 100, kk), MED_Y], fill=SAGE_D + (190,), width=4)
    for i, x in enumerate(xs):
        s, a = S.pop(t, MED_T[i], .42)
        if a <= 0: continue
        glow = 1 + (.05 * math.sin((t - 10) * 6) if t > 10 else 0)
        put(c, MED, x, MED_Y + 5 * math.sin(t * 1.6 + i), s * 1.05 * glow, a)
        put(c, ICONS[i](t, clamp((t - MED_T[i]) / .9)), x, MED_Y + 5 * math.sin(t * 1.6 + i), s * .88 * glow, a)
        if 0 < t - MED_T[i] < 1.0:
            u = (t - MED_T[i]) / 1.0; r = 95 + 90 * out3(u)
            ring = Image.new("RGBA", (int(2 * r + 8),) * 2, (0, 0, 0, 0))
            ImageDraw.Draw(ring).ellipse([4, 4, 2 * r + 4, 2 * r + 4], outline=[ROSE_D, SAGE_D, TERRA][i] + (255,), width=4)
            put(c, ring, x, MED_Y, 1, (1 - u) * .6)
    # ---- finale glow + sparkles ----
    if t > 9.9:
        u = t - 9.9
        for q in range(8):
            ph = (u * .55 + q * .125) % 1; x = 120 + q * 120 + 25 * math.sin(t + q)
            put(c, SPARK4, x, 1300 - 330 * ph, .5 * (1 - ph) + .2, (1 - ph) * clamp(u / .5))
        # hand-drawn underline under the last line
        uu = clamp((t - 9.9) / .7)
        if uu > 0:
            d = ImageDraw.Draw(c, "RGBA"); pts = []
            for i in range(41):
                f = i / 40
                if f > uu: break
                pts.append((300 + 480 * f, 934 + 8 * math.sin(f * 6) - 5 * f))
            if len(pts) > 1: d.line(pts, fill=TERRA + (255,), width=6, joint="curve")
    return c.convert("RGB")

SR = 44100
def synth():
    n = int(SR * DUR); y = np.zeros(n, np.float32); rng = np.random.default_rng(4)
    def add(t0, sig):
        i = int(t0 * SR)
        if i < n: y[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d=.6, g=.3, harm=(1, .35, .15), dec=5):
        tt = np.arange(int(SR * d)) / SR
        return (sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm)) * np.exp(-tt * dec) * np.minimum(1, tt * 400) * g).astype(np.float32)
    def chirp(f0, f1, d, g=.35, dec=12):
        tt = np.linspace(0, d, int(SR * d), endpoint=False)
        return (np.sin(2 * np.pi * (f0 * tt + (f1 - f0) * tt ** 2 / (2 * d))) * np.exp(-tt * dec / d) * np.minimum(1, tt * 600) * g).astype(np.float32)
    def scribble(t0, t1, g=.045):
        m = int(SR * (t1 - t0)); x = np.convolve(rng.standard_normal(m).astype(np.float32), np.ones(18) / 18, "same")
        add(t0, x * (.55 + .45 * np.sin(2 * np.pi * 7 * np.arange(m) / SR)) ** 2 * g * 3)
    add(0, tone(523, 1.4, .25)); add(.1, tone(784, 1.2, .18)); add(.2, tone(1047, 1.0, .12))
    scribble(.05, 3.5); scribble(4.55, 10.0)
    add(2.8, chirp(300, 800, 1.2, .12, 3))                       # bloom swell
    for t0, f in zip(MED_T, (659, 784, 880)): add(t0, chirp(1250, 560, .08, .3)); add(t0 + .05, tone(f, .9, .25))
    t0 = 9.9
    while t0 < 13.5:
        add(t0, chirp(90, 52, .14, .5, 5)); add(t0 + .16, chirp(80, 48, .12, .38, 5)); t0 += .8
    for i, f in enumerate((523, 659, 784, 1047, 1319)): add(9.95 + i * .1, tone(f, 1.8, .2))
    return (np.clip(y * .85, -1, 1) * 32767).astype(np.int16)

if __name__ == "__main__":
    aud = "/home/user/Claude/stories/_audio6.wav"
    with wave.open(aud, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(synth().tobytes())
    if len(sys.argv) > 1 and sys.argv[1] == "prev":
        ts = [float(x) for x in sys.argv[2].split(",")]
        sh = Image.new("RGB", (len(ts) * 270, 480))
        for i, tt in enumerate(ts): sh.paste(frame(tt).resize((270, 480)), (i * 270, 0))
        sh.save("/home/user/Claude/stories/_sheet6.jpg"); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", aud, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
                          "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", OUT)
