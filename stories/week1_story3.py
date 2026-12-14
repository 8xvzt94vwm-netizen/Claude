#!/usr/bin/env python3
"""Dr Shreeja - Week 1 Story 3: Myth/Fact poll (folic acid) + reveal. Beige + light pink. 1080x1920, 30fps, 10s.
Poll space (y ~1130-1500) is kept clear for the Instagram Myth/Fact sticker."""
import math, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw
import week1_story2  # applies the beige/light-pink background to the shared helpers
import week1_story1 as S
from week1_story1 import (W, H, FPS, PLUM, PINK_D, PINK_L, CREAM, WHITE, clamp, out3, in3, back, put, rrect,
                          text_sprite, emoji, compose, FRE7, FRE6, NUN9)

OUT = sys.argv[1] if len(sys.argv) > 1 else "/home/user/Claude/stories/week1_story3.mp4"
DUR = 10.0
SAND = (226, 200, 170); BLUSH2 = (246, 192, 205)
A_END, T_WIPE, B0 = 4.5, 4.65, 5.0

# ---- phase A sprites ----
TITLE = text_sprite("Myth or Fact?", FRE7(120), PLUM)
CHIP = rrect(330, 74, 37, PLUM + (255,))
CHIP_FULL = compose([(CHIP, CHIP.width / 2, CHIP.height / 2 - 4),
                     (text_sprite("QUICK POLL", FRE6(36), CREAM, spacing=3), CHIP.width / 2, CHIP.height / 2 - 6)],
                    CHIP.width, CHIP.height)

def quote_card(text, font, h, mark=True):
    base = rrect(900, h, 46, (255, 252, 248, 250))
    t = text_sprite(text, font, PLUM, spacing=10)
    parts = [(base, base.width / 2, base.height / 2 - 4), (t, base.width / 2, base.height / 2 - 2)]
    if mark: parts.append((text_sprite("“", FRE7(150), PINK_D), 120, 95))
    return compose(parts, base.width, base.height)
Q_TEXT = "I eat healthy food,\nso I don't need folic\nacid supplements."
Q_A = quote_card(Q_TEXT, FRE6(56), 340)
BOWL, PILL = emoji("🥗", 140), emoji("💊", 140)
EQ = text_sprite("=", FRE7(110), PLUM)
QM = text_sprite("?", FRE7(100), PINK_D)

# ---- phase B sprites ----
STAMP_W, STAMP_H = 470, 220
def stamp():
    S4 = 3; im = Image.new("RGBA", ((STAMP_W + 60) * S4, (STAMP_H + 60) * S4), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30 * S4, 30 * S4, (30 + STAMP_W) * S4, (30 + STAMP_H) * S4], 40 * S4,
                        fill=(255, 252, 248, 255), outline=PINK_D + (255,), width=14 * S4)
    im = im.resize((STAMP_W + 60, STAMP_H + 60), Image.LANCZOS)
    t = text_sprite("MYTH", FRE7(150), PINK_D)
    im.alpha_composite(t, (int((im.width - t.width) / 2), int((im.height - t.height) / 2) - 6))
    return S.shadow_of(im, 14, 10, .3)
STAMP = stamp()

Q_B_TEXT = "I eat healthy food,\nso I don't need folic acid\nsupplements."
Q_B = quote_card(Q_B_TEXT, FRE6(46), 250, mark=False)
LINE_Y = [50 + 40 + 40 + k * 0 for k in range(3)]  # computed below from text metrics

# main explanation card
M_W, M_H = 900, 420
MAIN = rrect(M_W, M_H, 46, (255, 252, 248, 250))
def main_sprite():
    im = MAIN.copy(); d = ImageDraw.Draw(im); f = NUN9(52)
    lines = [[("A healthy diet is important,", PLUM)],
             [("but ", PLUM), ("folic acid", PINK_D), (" supplementation", PINK_D)],
             [("is recommended ", PLUM), ("before", PINK_D)],
             [("conception.", PINK_D)]]
    y = 40 + 56
    for ln in lines:
        wt = sum(d.textlength(s, font=f) for s, _ in ln); x = 40 + (M_W - wt) / 2
        for s, col in ln: d.text((x, y), s, font=f, fill=col); x += d.textlength(s, font=f)
        y += 76
    return im
MAIN_FULL = main_sprite()

DOC_W, DOC_H = 900, 250
DOC = rrect(DOC_W, DOC_H, 46, PLUM + (255,))
def doc_sprite():
    im = DOC.copy(); d = ImageDraw.Draw(im); f = FRE7(52)
    lines = [[("Consult your gynaecologist", CREAM)], [("for the ", CREAM), ("appropriate dose.", PINK_L)]]
    y = 40 + 62
    for ln in lines:
        wt = sum(d.textlength(s, font=f) for s, _ in ln); x = 40 + (DOC_W - wt) / 2
        for s, col in ln: d.text((x, y), s, font=f, fill=col); x += d.textlength(s, font=f)
        y += 72
    return im
DOC_FULL = doc_sprite()
PILL_S = emoji("💊", 90); SPARK = emoji("✨", 70)

def struck(p):
    """Q_B with a pink strike-through drawn across its 3 lines, p = 0..1"""
    im = Q_B.copy()
    if p <= 0: return im
    d = ImageDraw.Draw(im); f = FRE6(46)
    lines = Q_B_TEXT.split("\n"); lh = 46 * 1.2 + 10
    total = 3 * p
    for k, ln in enumerate(lines):
        seg = clamp(total - k)
        if seg <= 0: break
        wl = d.textlength(ln, font=f); y = 40 + 125 - 3 * lh / 2 + lh * (k + .5) + 4
        x0 = 40 + (900 - wl) / 2 - 8; x1 = x0 + (wl + 16) * seg
        d.line([x0, y, x1, y], fill=PINK_D, width=8)
    return im

def frame(t):
    c = Image.new("RGBA", (W, H)); S.draw_bg(c, t)
    if t < A_END + .3:
        def settle(d, delay=0):
            x = clamp((t - delay) / d); sc, al = .9 + .1 * back(x, 1.6), 1.0
            if t > A_END:
                e = in3((t - A_END) / .22); sc *= 1 - .18 * e; al = 1 - e
            return sc, al
        s, a = settle(.5); put(c, CHIP_FULL, W / 2, 235, s, a); put(c, TITLE, W / 2, 365, s, a)
        put(c, week1_story2.SPARK, W / 2 + 385, 330, s * (1 + .08 * math.sin(t * 4)), a, rot=12 * math.sin(t * 2.5))
        s, a = settle(.5, .1); put(c, Q_A, W / 2, 665 + 5 * math.sin(t * 2.2), s, a)
        s, a = settle(.5, .2)
        bob = lambda ph: 12 * math.sin(t * 3 + ph)
        put(c, BOWL, W / 2 - 230, 960 + bob(0), s, a, rot=6 * math.sin(t * 2))
        put(c, EQ, W / 2, 960, s, a)
        put(c, PILL, W / 2 + 230, 960 + bob(2), s, a, rot=-10 * math.sin(t * 2.3))
        put(c, QM, W / 2 + 230, 845 + 6 * math.sin(t * 5), s * (1 + .1 * math.sin(t * 6)), a)
    # wipe (sand + blush)
    dr = ImageDraw.Draw(c)
    for i, col in enumerate((SAND, BLUSH2)):
        t0 = T_WIPE + i * .05
        for side in (0, 1):
            x0 = side * (W // 2)
            if t < t0: continue
            if t < t0 + .19: top, bot = 0, H * out3((t - t0) / .19)
            else:
                te = t - (t0 + .19) - .12 - .06 * side
                top, bot = (H * in3(te / .26) if te > 0 else 0), H
            if top < H and bot > top: dr.rectangle([x0 - 1, int(top), x0 + W // 2 + 1, int(bot)], fill=col + (255,))
    if t >= B0:
        # MYTH stamp slam
        u = t - (B0 + .15)
        if u >= 0:
            k = clamp(u / .2); s = 2.3 - 1.3 * out3(k); a = clamp(u * 12)
            shake = 14 * math.exp(-u * 9) * math.sin(u * 60) if u > .2 else 0
            put(c, STAMP, W / 2 + shake, 400 + shake * .5, s, a, rot=-7)
            if .18 < u < .6:  # impact ring
                r = 200 + 520 * out3((u - .18) / .42); al = 1 - (u - .18) / .42
                ring = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                ImageDraw.Draw(ring).ellipse([W / 2 - r, 400 - r * .55, W / 2 + r, 400 + r * .55], outline=PINK_D + (int(120 * al),), width=8)
                c.alpha_composite(ring)
        # original statement, struck through
        s, a = S.life(t, B0 + .4, 99, .34)
        if a > 0:
            p = clamp((t - (B0 + .85)) / .75)
            put(c, struck(p), W / 2, 690, s * .98, a * (1 if p < 1 else .85))
        s, a = S.life(t, B0 + 1.1, 99, .36)
        put(c, MAIN_FULL, W / 2, 1115, s, a)
        s, a = S.life(t, B0 + 2.7, 99, .36)
        if a > 0:
            put(c, DOC_FULL, W / 2, 1520, s, a)
            put(c, PILL_S, W / 2 + 395, 1385, s * (1 + .06 * math.sin(t * 5)), a, rot=14 * math.sin(t * 2.5))
    return c.convert("RGB")

def synth():
    SR = 44100; n = int(SR * DUR); y = np.zeros(n, np.float32); rng = np.random.default_rng(3)
    def add(t0, sig):
        i = int(t0 * SR); y[i:i + len(sig)] += sig[:max(0, n - i)]
    def chirp(f0, f1, d, g=.5, dec=19):
        tt = np.linspace(0, d, int(SR * d), endpoint=False)
        ph = 2 * np.pi * (f0 * tt + (f1 - f0) * tt ** 2 / (2 * d))
        return (np.sin(ph) * np.exp(-tt * dec / d) * np.minimum(1, tt * 800) * g).astype(np.float32)
    add(0, chirp(900, 1500, .12, .3))
    for p in (.1, .2): add(p, chirp(1250, 560, .075))
    for k in range(6): add(.6 + k * .65, chirp(1800, 1400, .03, .18))   # gentle bobbing ticks
    x = np.convolve(rng.standard_normal(int(SR * .42)), np.ones(40) / 40, "same") * np.sin(np.linspace(0, np.pi, int(SR * .42))) ** 2
    add(T_WIPE - .1, (x * .6).astype(np.float32))
    add(B0 + .15 + .12, chirp(220, 55, .25, .9, 6))                        # stamp thud
    add(B0 + .15 + .12, (rng.standard_normal(int(SR * .05)) * .25 * np.linspace(1, 0, int(SR * .05))).astype(np.float32))
    for t0 in (B0 + .4, B0 + 1.1, B0 + 2.7): add(t0, chirp(1250, 560, .075))
    for k in range(3): add(B0 + .85 + k * .25, chirp(2200, 1400, .045, .45))   # strike ticks
    add(B0 + 2.9, chirp(1500, 2500, .15, .3))
    return (np.clip(y * .9, -1, 1) * 32767).astype(np.int16)

if __name__ == "__main__":
    aud = "/home/user/Claude/stories/_audio3.wav"
    with wave.open(aud, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(synth().tobytes())
    if len(sys.argv) > 2 and sys.argv[2] == "prev":
        ts = (0, .6, 3.0, 4.4, 4.85, 5.3, 5.7, 6.4, 7.2, 8.4, 9.9)
        sh = Image.new("RGB", (len(ts) * 300, 533))
        for i, tt in enumerate(ts): sh.paste(frame(tt).resize((300, 533)), (i * 300, 0))
        sh.save("/home/user/Claude/stories/_sheet3.jpg"); sys.exit()
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-i", aud, "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT],
                         stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)): p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait(); print("done", OUT)
