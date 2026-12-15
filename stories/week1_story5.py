#!/usr/bin/env python3
"""Dr Shreeja - Week 1 Story 5, two parts: 'I have regular periods - is my fertility perfect?'
  python3 week1_story5.py poll    -> part 1 (poll, 6 s, poll space kept clear)
  python3 week1_story5.py reveal  -> part 2 (reveal, 10 s, longer so it can be read)
Ivory / dusty rose / terracotta / sage direction, serif text, shared helpers from week1_story4."""
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
import week1_story1 as S
import week1_story4 as M
from week1_story4 import (W, H, FPS, clamp, out3, in3, back, inout, put, shadow_of, draw2x, hand, serif, runs_sprite,
                          reveal, appear, leave, vis, draw_bg, SPARK4, PLUS, PAPER, IVORY2, ROSE, ROSE_L, ROSE_D, TERRA,
                          SAGE, SAGE_D, COCOA, lerp)

PART = sys.argv[1] if len(sys.argv) > 1 else "poll"
DIR = "/home/user/Claude/stories/"
OUT = DIR + f"week1_story5_{PART}.mp4"
DUR = 6.0 if PART == "poll" else 10.0

# ---------- cycle wheel ----------
WB, WR, N = 560, 200, 28
def sage_mix(col, k): return tuple(int(lerp(a, b, k)) for a, b in zip(col, SAGE))
def draw_wheel(t, mode_q, check_p, sage_k, pulse=0):
    S2 = 2; im = Image.new("RGBA", (WB * S2, WB * S2), (0, 0, 0, 0)); d = ImageDraw.Draw(im, "RGBA"); c = WB * S2 / 2
    d.ellipse([c - (WR + 38) * S2, c - (WR + 38) * S2, c + (WR + 38) * S2, c + (WR + 38) * S2], fill=(255, 253, 249, 150), outline=ROSE_L + (255,), width=5)
    ang0 = t * 1.35
    for i in range(N):
        a = math.radians(-90 + i * 360 / N); x, y = c + WR * S2 * math.cos(a), c + WR * S2 * math.sin(a)
        per = i < 5; r = (15 if per else 10) * S2
        d.ellipse([x - r, y - r, x + r, y + r], fill=sage_mix(TERRA if per else ROSE_L, sage_k) + (255,),
                  outline=sage_mix(ROSE_D if per else ROSE, sage_k) + (255,), width=3 * S2 // 2)
    # orbiting marker with a fading trail
    for k in range(7, -1, -1):
        a = ang0 - k * .13 - math.pi / 2; x, y = c + WR * S2 * math.cos(a), c + WR * S2 * math.sin(a); r = (20 - k * 1.6) * S2
        if k == 0: d.ellipse([x - r - 8, y - r - 8, x + r + 8, y + r + 8], outline=sage_mix(TERRA, sage_k) + (255,), width=8)
        else: d.ellipse([x - r * .5, y - r * .5, x + r * .5, y + r * .5], fill=sage_mix(ROSE_D, sage_k) + (int(150 - k * 17),))
    # centre disc
    cr = 118 * S2 * (1 + .02 * pulse)
    d.ellipse([c - cr, c - cr + 8, c + cr, c + cr + 8], fill=(60, 40, 40, 40))
    d.ellipse([c - cr, c - cr, c + cr, c + cr], fill=PAPER + (255,), outline=(232, 220, 206, 255), width=4)
    if mode_q:
        f = serif(int(190 * S2), 700); sc = 1 + .07 * math.sin(t * 5)
        d.text((c, c - 6), "?", font=serif(int(190 * S2 * sc), 700), fill=ROSE_D + (255,), anchor="mm")
    elif check_p > 0:
        d.ellipse([c - 86 * S2, c - 86 * S2, c + 86 * S2, c + 86 * S2], fill=SAGE + (255,))
        pts = [(-38, 2), (-10, 32), (42, -30)]; segs = [(pts[0], pts[1]), (pts[1], pts[2])]
        tot = sum(math.dist(a, b) for a, b in segs); run = clamp(check_p) * tot
        for a, b in segs:
            L = math.dist(a, b); k = clamp(run / L); run -= L
            if k <= 0: break
            e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            d.line([c + a[0] * S2, c + a[1] * S2, c + e[0] * S2, c + e[1] * S2], fill=(255, 255, 255, 255), width=16 * S2)
            for p in (a, e): d.ellipse([c + p[0] * S2 - 8 * S2, c + p[1] * S2 - 8 * S2, c + p[0] * S2 + 8 * S2, c + p[1] * S2 + 8 * S2], fill=(255, 255, 255, 255))
    return im.resize((WB, WB), Image.LANCZOS)

CHIP_TXT = serif(40, 700)
def chip(label, emo):
    w, h = 290, 88
    base = draw2x(w, h, lambda d, s: d.rounded_rectangle([2 * s, 2 * s, (w - 2) * s, (h - 2) * s], (h // 2) * s, fill=PAPER + (255,), outline=(232, 220, 206, 255), width=3 * s))
    base = shadow_of(base, 10, 7, .2)
    disc = draw2x(64, 64, lambda d, s: d.ellipse([2 * s, 2 * s, 62 * s, 62 * s], fill=ROSE_L + (255,)))
    base.alpha_composite(disc, (12, 12)); e = S.emoji(emo, 36); base.alpha_composite(e, (12 + 32 - e.width // 2, 12 + 32 - e.height // 2))
    tx = runs_sprite([(label, COCOA)], serif(38, 700)); base.alpha_composite(tx, (84 - 18, (h - tx.height) // 2 + 2))
    return base
FACTORS = [("Ovulation", "🌸"), ("Hormones", "💧"), ("Age", "⏳"), ("Lifestyle", "🌿")]
CHIPS = [chip(l, e) for l, e in FACTORS]

def chip_sprite_label(txt, bg):
    t = runs_sprite([(txt, (255, 253, 249))], serif(36, 700)); w, h = t.width + 30, 66
    b = draw2x(w, h, lambda d, s: d.rounded_rectangle([0, 0, w * s, h * s], (h // 2) * s, fill=bg + (255,)))
    b = shadow_of(b, 8, 5, .2); b.alpha_composite(t, (15, (h - t.height) // 2)); return b
TAG_Q = chip_sprite_label("QUICK POLL", COCOA)
TAG_A = chip_sprite_label("THE ANSWER", SAGE_D)

Q_LINES = [runs_sprite([("I have regular periods.", COCOA)], hand(122, 600)),
           runs_sprite([("Does that mean my", COCOA)], hand(122, 600)),
           runs_sprite([("fertility is ", COCOA), ("perfect?", TERRA)], hand(122, 700))]
A_LINES = [runs_sprite([("Regular periods are", COCOA)], hand(104, 600)),
           runs_sprite([("a ", COCOA), ("positive sign,", SAGE_D)], hand(104, 700)),
           runs_sprite([("but fertility depends on", COCOA)], hand(104, 600)),
           runs_sprite([("several other factors", TERRA), (" too.", COCOA)], hand(104, 700))]

def frame_poll(t):
    c = Image.new("RGBA", (W, H)); draw_bg(c, t)
    x = clamp(t / .5); sc = .92 + .08 * back(x, 1.6)
    put(c, TAG_Q, W / 2, 235, sc, 1)
    for i, ln in enumerate(Q_LINES):
        sp = reveal(ln, clamp((t - .1 - i * .8) / .8), 90)
        if sp is not None: put(c, sp, W / 2, 365 + i * 122, 1, 1)
    put(c, draw_wheel(t, True, 0, 0), W / 2, 965 + 8 * math.sin(t * 1.8), .8 * sc, 1)
    # gentle sparkles around the wheel
    for q in range(4):
        ph = (t * .7 + q * .25) % 1
        put(c, SPARK4, 230 + q * 205 + 20 * math.sin(t * 2 + q), 1100 - 160 * ph, .4 * (1 - ph) + .15, (1 - ph) * .8)
    return c.convert("RGB")

CH_POS = [(185, 990), (895, 990), (185, 1270), (895, 1270)]
WY = 1130
def frame_reveal(t):
    c = Image.new("RGBA", (W, H)); draw_bg(c, t)
    x = clamp(t / .5); sc = .92 + .08 * back(x, 1.6)
    put(c, TAG_A, W / 2, 235, sc, 1)
    for i, ln in enumerate(A_LINES):
        sp = reveal(ln, clamp((t - .15 - i * .9) / .9), 90)
        if sp is not None: put(c, sp, W / 2, 385 + i * 124, 1, 1)
    chk = out3((t - .6) / .8); sk = clamp((t - .9) / 1.0)
    pul = max(0, math.sin((t - 1.4) * 3)) * (1 if t > 1.4 else 0)
    put(c, draw_wheel(t + 1.0, False, chk, sk, pul), W / 2, WY + 8 * math.sin(t * 1.8), .85 * sc, 1)
    if 1.2 < t < 2.4:  # soft sage burst when the tick lands
        u = (t - 1.2) / 1.2; r = 140 + 260 * out3(u)
        ring = Image.new("RGBA", (int(2 * r + 8),) * 2, (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse([4, 4, 2 * r + 4, 2 * r + 4], outline=SAGE_D + (255,), width=5)
        put(c, ring, W / 2, WY, 1, (1 - u) * .6)
        for q in range(6):
            a = math.radians(q * 60 + 15); put(c, SPARK4, W / 2 + math.cos(a) * (150 + 140 * u), WY + math.sin(a) * (150 + 140 * u), .55 * (1 - u) + .15, 1 - u)
    # factor chips
    d = ImageDraw.Draw(c, "RGBA")
    for i, (cx, cy) in enumerate(CH_POS):
        t0 = 3.7 + i * .55; s, a = S.pop(t, t0, .4)
        if a <= 0: continue
        wx = W / 2 + (-1 if cx < W / 2 else 1) * 150; wy = WY + (-1 if cy < WY else 1) * 110
        ex = cx + (145 if cx < W / 2 else -145)
        p = out3((t - t0) / .5)
        d.line([lerp(ex, wx, p), lerp(cy, wy, p), ex, cy] if False else [ex, cy, lerp(ex, wx, p), lerp(cy, wy, p)], fill=SAGE_D + (int(200 * a),), width=4)
        put(c, CHIPS[i], cx, cy + 6 * math.sin(t * 1.7 + i), s, a)
    if t > 6.2:  # closing shimmer
        for q in range(5):
            ph = (t * .6 + q * .2) % 1; put(c, SPARK4, 130 + q * 200 + 25 * math.sin(t + q), 1480 - 90 * ph, .45 * (1 - ph) + .15, (1 - ph) * .85)
    return c.convert("RGB")

SR = 44100
def synth():
    n = int(SR * DUR); y = np.zeros(n, np.float32); rng = np.random.default_rng(9)
    def add(t0, sig):
        i = int(t0 * SR)
        if i < n: y[i:i + len(sig)] += sig[:max(0, n - i)]
    def tone(f, d=.6, g=.3, harm=(1, .35, .15), dec=5):
        tt = np.arange(int(SR * d)) / SR
        return (sum(h * np.sin(2 * np.pi * f * (k + 1) * tt) for k, h in enumerate(harm)) * np.exp(-tt * dec) * np.minimum(1, tt * 400) * g).astype(np.float32)
    def chirp(f0, f1, d, g=.35, dec=12):
        tt = np.linspace(0, d, int(SR * d), endpoint=False)
        return (np.sin(2 * np.pi * (f0 * tt + (f1 - f0) * tt ** 2 / (2 * d))) * np.exp(-tt * dec / d) * np.minimum(1, tt * 600) * g).astype(np.float32)
    def scribble(t0, t1, g=.05):
        m = int(SR * (t1 - t0)); x = np.convolve(rng.standard_normal(m).astype(np.float32), np.ones(18) / 18, "same")
        add(t0, x * (.55 + .45 * np.sin(2 * np.pi * 7 * np.arange(m) / SR)) ** 2 * g * 3)
    add(0, tone(659, 1.0, .28)); add(.08, tone(988, .8, .18))
    if PART == "poll":
        scribble(.1, 2.5)
        for k in range(6): add(.4 + k * .9, chirp(1800, 1300, .04, .2))
        add(2.6, tone(784, .6, .15))
    else:
        scribble(.15, 3.7)
        add(.6, chirp(1250, 560, .08, .3)); add(1.2, tone(784, .8, .28)); add(1.35, tone(1175, 1.0, .22))
        for i in range(4): add(3.7 + i * .55, chirp(1250, 560, .08, .35)); add(3.75 + i * .55, tone(880 + i * 110, .5, .12))
        for i, f in enumerate((523, 659, 784, 1047)): add(6.3 + i * .09, tone(f, 1.6, .2))
    return (np.clip(y * .85, -1, 1) * 32767).astype(np.int16)

if __name__ == "__main__":
    frame = frame_poll if PART == "poll" else frame_reveal
    aud = DIR + f"_audio5_{PART}.wav"
    with wave.open(aud, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(synth().tobytes())
    if len(sys.argv) > 2 and sys.argv[2] == "prev":
        ts = [float(x) for x in sys.argv[3].split(",")]
        sh = Image.new("RGB", (len(ts) * 300, 533))
        for i, tt in enumerate(ts): sh.paste(frame(tt).resize((300, 533)), (i * 300, 0))
        sh.save(DIR + f"_sheet5_{PART}.jpg"); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                          "-i", "-", "-i", aud, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-profile:v", "high",
                          "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", OUT)
