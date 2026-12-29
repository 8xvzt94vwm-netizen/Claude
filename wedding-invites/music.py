#!/usr/bin/env python3
"""Original music for the invite, synthesised from scratch (needs numpy + ffmpeg).   python3 music.py"""
import numpy as np, subprocess, os, sys
SR = 44100; rng = np.random.default_rng(4); HERE = os.path.dirname(os.path.abspath(__file__))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

class Mix:
    def __init__(s, dur): s.n = int(dur * SR); s.dry = np.zeros((s.n, 2)); s.wet = np.zeros((s.n, 2))
    def add(s, x, t, g=1., pan=0., rev=.25):
        i = int(t * SR); x = x[:max(0, s.n - i)]
        if i < 0 or not len(x): return
        st = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1) * g
        s.dry[i:i + len(x)] += st; s.wet[i:i + len(x)] += st * rev
    def out(s, name, rt=2.2, fade=2.5):
        n = int(rt * SR); t = np.arange(n) / SR; N = 1 << int(np.ceil(np.log2(s.n + n))); y = s.dry.copy()
        for c in (0, 1):
            ir = rng.standard_normal(n) * np.exp(-6.9 * t / rt); ir = np.convolve(ir, np.ones(5) / 5, 'same'); ir /= np.sqrt((ir ** 2).sum())
            y[:, c] += np.fft.irfft(np.fft.rfft(s.wet[:, c], N) * np.fft.rfft(ir, N), N)[:s.n]
        y /= np.percentile(np.abs(y), 99.7) * 1.45; y = np.tanh(y * 1.15) * .86
        f = int(fade * SR); y[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5; y[:400] *= np.linspace(0, 1, 400)[:, None]
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', '-', '-b:a', '160k', os.path.join(HERE, name)], stdin=subprocess.PIPE)
        p.communicate((y * 32767).astype('<i2').tobytes()); print(name, 'rms per 5s:', [round(float(np.sqrt((y[i:i + 5 * SR] ** 2).mean())), 3) for i in range(0, s.n - SR, 5 * SR)])

_pc = {}
def pluck(m, dur=1.6, bright=.6, damp=.996):
    """Karplus-Strong string, computed one period at a time"""
    k = (m, dur, bright, damp)
    if k in _pc: return _pc[k]
    f = hz(m); N = int(SR / f - .5); n = int(dur * SR); x = rng.uniform(-1, 1, N)
    for _ in range(int((1 - bright) * 8)): x = .5 * (x + np.roll(x, 1))
    x -= x.mean(); out = [x]
    for _ in range(n // N + 1): x = damp * .5 * (x + np.concatenate([[out[-2][-1] if len(out) > 1 else 0.], x[:-1]])); out.append(x)
    y = np.concatenate(out)[:n]
    want = SR / f; have = N + .5; y = np.interp(np.arange(int(n * want / have)) * have / want, np.arange(n), y)  # fine tuning
    y *= np.minimum(1, np.arange(len(y))[::-1] / 2000); y /= np.abs(y).max() + 1e-9; _pc[k] = y; return y

def flute(notes, vib=.22, breath=.05):
    """Bansuri line with glides. notes = [(start, length, midi, level)]"""
    end = max(a + b for a, b, *_ in notes) + .6; n = int(end * SR); t = np.arange(n) / SR
    pitch = np.zeros(n); amp = np.zeros(n); vd = np.zeros(n); notes = sorted(notes)
    for k, (a, d, m, g) in enumerate(notes):
        i, j = int(a * SR), int((a + d) * SR); nx = int(notes[k + 1][0] * SR) if k + 1 < len(notes) else n
        pitch[i if k else 0:nx] = m; amp[i:j] = g * (.86 + .14 * np.sin(np.linspace(0, np.pi, j - i))); vd[i:j] = np.clip((np.arange(j - i) / SR - .22) / .4, 0, 1)
    def sm(x, ms): k = int(ms * SR / 1000); c = np.cumsum(np.pad(x, (k, 0), 'edge')); y = (c[k:] - c[:-k]) / k; return y
    pitch = sm(sm(pitch, 45), 45); amp = sm(sm(amp, 40), 30); vd = sm(vd, 60)
    f = hz(pitch + vib * vd * np.sin(2 * np.pi * 5.1 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) + .34 * np.sin(2 * ph + .4) + .13 * np.sin(3 * ph + 1) + .05 * np.sin(4 * ph)
    nz = rng.standard_normal(n); nz = np.convolve(nz, np.ones(6) / 6, 'same') - np.convolve(nz, np.ones(40) / 40, 'same')
    return (y * (1 + .05 * vd * np.sin(2 * np.pi * 5.1 * t + 1)) * .6 + nz * breath * 3) * amp

def env(d, a=.003, k=5.): t = np.arange(int(d * SR)) / SR; return t, np.minimum(1, t / a) * np.exp(-k * t / d)
def bass_drum(f=62, d=.5): t, e = env(d, .002, 6); return np.sin(2 * np.pi * (f * t + 34 * (1 - np.exp(-t * 34)) / 34 * 2.2)) * e + .25 * rng.standard_normal(len(t)) * np.exp(-t * 240)
def slap(f=420, d=.13): t, e = env(d, .001, 6); nz = rng.standard_normal(len(t)); return (.55 * np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 1.62 * t) + .4 * (nz - np.roll(nz, 1)) * np.exp(-t * 60)) * e
def tabla_na(f=330, d=.4): t, e = env(d, .001, 7); return (np.sin(2 * np.pi * f * t) + .6 * np.sin(2 * np.pi * 2.01 * f * t) + .35 * np.sin(2 * np.pi * 3.02 * f * t)) * e * .6 + .15 * rng.standard_normal(len(t)) * np.exp(-t * 300)
def tabla_ge(d=.55): t, e = env(d, .003, 5); return np.sin(2 * np.pi * (78 * t + 9 * np.sin(np.minimum(t * 9, 1.6)) * .12)) * e
def ghungroo(d=.11): t, e = env(d, .002, 5); return sum(np.sin(2 * np.pi * f * t + p) for f, p in ((5230, 0), (6870, 1), (8110, 2), (9340, .5))) * e * .22
def bell(f, d=5., s=1.): 
    t = np.arange(int(d * SR)) / SR; return sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * k / d) for r, a, k in ((.5, .45, 4), (1, 1, 5), (1.19, .5, 7), (1.503, .4, 8), (2.0, .55, 9), (2.74, .32, 13), (3.01, .2, 15), (4.17, .16, 22))) * np.minimum(1, t / .0015) * .4 * s
def whoosh(d=.7, hi=True): n = int(d * SR); nz = rng.standard_normal(n); k = 8 if hi else 40; nz = np.convolve(nz, np.ones(k) / k, 'same') * np.sqrt(k); return nz * np.sin(np.linspace(0, np.pi, n)) ** 2 * .5
def boom(d=1.2): t, e = env(d, .004, 6); nz = np.convolve(rng.standard_normal(len(t)), np.ones(30) / 30, 'same') * 5; return (nz * .5 + np.sin(2 * np.pi * 52 * t)) * e
def horn(d=.2): t = np.arange(int(d * SR)) / SR; return sum(np.sin(2 * np.pi * f * k * t) / k for f in (311, 392) for k in (1, 2, 3, 4, 5)) * np.minimum(1, t / .012) * np.minimum(1, (d - t) / .03) * .3
def drone(root, dur, lv=1.):
    out = np.zeros(int((dur + 4) * SR)); t = 0; i = 0
    while t < dur:  # tanpura: pa sa sa SA, each string blooming
        m = root + (-5, 0, 0, -12)[i % 4]; x = pluck(m, 3.6, .9, .9985); k = int(t * SR); u = np.arange(len(x)) / SR; x = x * (1 - np.exp(-u * 14)); x = x[:len(out) - k]; out[k:k + len(x)] += x; t += .72; i += 1
    return out * lv

def riya():
    """Loops: santoor arpeggios, bansuri, soft strings. 72 s at 60 beats a minute"""
    M = Mix(76); S = 62; ch = [(0, 4, 7), (-3, 0, 4), (5, 9, 12), (7, 11, 14), (0, 4, 7), (-3, 0, 4), (2, 5, 9), (7, 11, 14)]
    def pad(ns, d):
        t = np.arange(int(d * SR)) / SR; e = np.minimum(1, t / 1.6) * np.minimum(1, (d - t) / 1.8); y = 0
        for n in ns:
            for det in (-.05, .04): f = hz(S - 12 + n + det); y = y + sum(np.sin(2 * np.pi * f * k * t + k * det * 40) / k ** 1.9 for k in range(1, 7))
        return y * e * .1
    for b in range(18):
        t = b * 4.; c = ch[b % 8]; M.add(pad(c, 5.6), t, .5 if b > 1 else .3, 0, .6)
        for i, k in enumerate((0, 1, 2, 3, 4, 3, 2, 1)):
            n = c[k % 3] + 12 * (k // 3); M.add(pluck(S + 12 + n, 2.4, .5), t + i * .5 + rng.uniform(0, .012), .22 if i else .3, (-1) ** i * .35, .6)
        M.add(pluck(S - 12 + c[0], 3.4, .3), t, .45, 0, .2)
        if b >= 6:
            for i in range(8): M.add(tabla_ge() if i in (0, 5) else tabla_na(hz(S + 5)), t + i * .5, .26 if i in (0, 5) else .1, .1, .3) if i in (0, 2, 3, 5, 6) else M.add(ghungroo(), t + i * .5, .16, -.3, .4)
    a = [(0, 1.9, 7), (2, .9, 9), (3, .9, 7), (4, 2.6, 4), (7, .45, 2), (7.5, .45, 4), (8, 1.9, 9), (10, .9, 12), (11, .9, 9), (12, 3.4, 11)]; b_ = [(16, 1.4, 12), (17.5, .45, 14), (18, 1.9, 16), (20, .9, 14), (21, .9, 12), (22, 1.8, 9), (24, 1.4, 9), (25.5, .45, 7), (26, 1.8, 5), (28, 3.2, 7)]
    for t0, up, g in ((8, 0, .3), (40, 0, .34)): M.add(flute([(x, d, S + 12 + n, 1) for x, d, n in a + b_], .22, .05), t0, g, 0, .8)
    M.add(bell(hz(S + 7), 6), .2, .2, 0, .8); M.add(bell(hz(S + 12), 6), 36, .14, .2, .8)
    M.out(os.path.join('riya-udit', 'music.mp3'), 3, 3)

def divine():
    """The sunrise darshan: tanpura, temple bells, bansuri in raag Bhupali, soft tabla"""
    M = Mix(73); S = 61; M.add(drone(S - 12, 67), .1, .27, -.2, .3); M.add(drone(S - 12, 66.6), .46, .2, .25, .3)
    for t, g in ((.3, 1), (1.3, .7), (7.6, .8), (17, .4), (25.2, .4), (38, .5), (49, .35), (58.2, .8), (68, .5)): M.add(bell(hz(S + 7), 6), t, .5 * g, 0, .7)
    fl = lambda t, L, g=.4, up=12: M.add(flute([(a, d, S + up + n, 1) for a, d, n in L], .28, .06), t, g, -.05, .8)
    A = [(0, 1.3, 7), (1.3, .3, 9), (1.6, .3, 7), (1.9, 1.2, 4), (3.2, .3, 7), (3.5, .3, 9), (3.8, 1.7, 12), (5.6, .28, 14), (5.88, .28, 12), (6.16, .9, 9), (7.1, .3, 7), (7.4, 1.4, 7)]
    C = [(0, 1.1, 4), (1.2, .4, 7), (1.6, 1.4, 9), (3.1, .4, 7), (3.5, .4, 9), (3.9, 1.6, 12), (5.6, .4, 9), (6, 1.8, 7)]; D = [(0, 1.2, 16), (1.2, .4, 14), (1.6, 1.3, 12), (3, .4, 9), (3.4, .4, 12), (3.8, 1.5, 14), (5.4, .4, 12), (5.8, 2.2, 12)]; Z = [(0, 1.2, 12), (1.2, .4, 9), (1.6, .4, 7), (2, 1.3, 4), (3.4, .4, 2), (3.8, .4, 4), (4.2, 2.8, 0)]
    fl(2, Z[2:], .28); fl(8.6, A, .42); fl(17.4, C, .36); fl(25.6, A, .38); fl(33, C, .3); fl(38.6, D, .4); fl(46.6, Z[:3], .3); fl(49.6, A, .36); fl(59, Z, .42)
    for t in (8, 17, 25.2, 38, 49, 58.2):
        for i, n in enumerate([0, 4, 7, 9, 12, 16, 19, 21, 24]): M.add(pluck(S + n, 2.6, .55), t + i * .085, .24, i * .14 - .55, .7)
    B = .625
    for i in range(int((57.5 - 17) / (B / 2))):
        t = 17 + i * B / 2; b = i % 8
        if b in (0, 5): M.add(tabla_ge(), t, .42, -.1, .2)
        if b in (0, 2, 3, 6): M.add(tabla_na(hz(S + 5)), t, .17, .15, .3)
        M.add(ghungroo(), t, .13, .4 * (-1) ** i, .35)
    for i in range(24): M.add(pluck(S + [0, 7, 4, 9, 7, 12, 9, 4][i % 8], 1.8, .4), 9 + i * .333, .1, (-1) ** i * .5, .6)
    M.out(os.path.join('riya-udit', 'divine.mp3'), 3.2, 3)

def vrindavan():
    """The Vrindavan film: bansuri and santoor in raag Yaman over tanpura, no drums until the ceremonies. 87 s"""
    M = Mix(91); S = 60; M.add(drone(S - 12, 85), .1, .22, -.25, .3); M.add(drone(S - 12, 84.6), .5, .16, .25, .3)
    for t, g in ((.4, .8), (5.2, .7), (10.2, .9), (21.9, .5), (31.5, .4), (46.1, .7), (59.7, .7), (75.7, .8), (84, .5)): M.add(bell(hz(S + 7), 6), t, .42 * g, 0, .75)
    fl = lambda t, L, g=.38, up=12: M.add(flute([(a, d, S + up + n, 1) for a, d, n in L], .3, .055), t, g, -.05, .85)
    A = [(0, 1.5, 4), (1.6, .45, 6), (2.1, 1.7, 7), (4, .5, 9), (4.5, .5, 7), (5, 1.6, 4), (6.8, .45, 2), (7.3, 2.0, 4)]
    B = [(0, 1.2, 7), (1.3, .4, 9), (1.8, 1.7, 11), (3.7, .45, 12), (4.2, .45, 11), (4.7, 1.5, 9), (6.4, .45, 7), (6.9, 2.1, 7)]
    C = [(0, 1.4, 12), (1.5, .4, 14), (2, 1.8, 16), (4, .45, 14), (4.5, .45, 12), (5, 1.4, 11), (6.6, .45, 9), (7.1, 2.0, 7)]
    Z = [(0, 1.5, 7), (1.6, .5, 4), (2.2, 1.4, 2), (3.8, .5, 4), (4.4, 3.2, 0)]
    fl(1.0, Z[:3], .28); fl(10.8, A, .38); fl(22.6, C, .4); fl(32.4, A, .34); fl(39, Z, .32); fl(47, B, .36); fl(60.6, C, .4); fl(70, B, .32); fl(76.6, Z, .4)
    ch = [(0, 4, 7), (2, 6, 9), (4, 7, 11), (-1, 2, 7), (0, 4, 7), (-3, 0, 4), (2, 6, 9), (-5, -1, 2)]
    for b in range(19): # santoor, four soft notes to a bar
        t = 10.4 + b * 3.6; c = ch[b % 8]
        if t > 78: break
        for i, k in enumerate((0, 1, 2, 3, 2, 1)): M.add(pluck(S + 12 + c[k % 3] + 12 * (k // 3), 2.6, .45), t + i * .6 + rng.uniform(0, .015), .19 if i else .27, (-1) ** i * .4, .65)
        M.add(pluck(S - 12 + c[0], 3.6, .3), t, .34, 0, .25)
    for t in (4.9, 10.2, 21.9, 31.5, 46.1, 59.7, 75.7):
        for i, n in enumerate([0, 4, 7, 11, 12, 16, 19, 23, 24]): M.add(pluck(S + n, 2.8, .5), t + i * .1, .2, i * .14 - .55, .75)
    for a, z in ((49, 58.6), (62.5, 74.5)): # a light tabla under the two ceremonies
        for i in range(int((z - a) / .6)):
            if i % 6 in (0, 3): M.add(tabla_ge(), a + i * .6, .26, -.1, .3)
            if i % 6 in (0, 2, 5): M.add(tabla_na(hz(S + 7)), a + i * .6, .1, .15, .4)
            M.add(ghungroo(), a + i * .6, .09, .4 * (-1) ** i, .4)
    M.out(os.path.join('vrindavan', 'music.mp3'), 4, 4)

for f in (riya, divine, vrindavan):
    if len(sys.argv) < 2 or sys.argv[1] == f.__name__: f()
