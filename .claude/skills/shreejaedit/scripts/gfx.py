#!/usr/bin/env python3
"""Step 4: animated captions + motion graphics + SFX over base.mp4, loudness-normalised final encode.

  gfx.py WORKDIR SPEC.json OUT.mp4 [--dry] [--preview 1.5,3.2,...] [--srt OUT.srt]

  --dry       resolve the spec, print the caption groups, element timeline and layout warnings, write the SRT
  --preview   also render still frames WORKDIR/prev_<t>.jpg plus a tiled WORKDIR/previews.jpg
Without flags: full render to OUT.mp4 (+ OUT-captions.srt next to it unless --srt is given).

The look (palette, fonts, sizes, easing, timings, SFX) is fixed in this file on purpose; spec.json only
says WHAT to show and WHEN. See references/graphics-spec.md for every element type and option.
"""
import argparse, difflib, functools, json, math, os, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import merge_words, norm_word

ap = argparse.ArgumentParser()
ap.add_argument('work'); ap.add_argument('spec'); ap.add_argument('out')
ap.add_argument('--dry', action='store_true')
ap.add_argument('--preview', default=None)
ap.add_argument('--srt', default=None)
ARGS = ap.parse_args()
WORK = ARGS.work
FONTS = str(HERE.parent / 'assets' / 'fonts')
SPEC = json.load(open(ARGS.spec))

plan = json.load(open(f'{WORK}/plan.json'))
FPS = plan['fps']; TOTAL = plan['total_frames']
SPEECH_END = plan['speech_end_frame'] / FPS
HAS_CARD = bool(plan.get('endcard'))
END_T = (SPEECH_END if HAS_CARD else TOTAL / FPS) + 1.0
W, H = 1080, 1920

# ================================================================ house style (do not change per episode)
CREAM = (251, 247, 242); PLUM = (59, 36, 66); PINK = (239, 139, 156); PINK_D = (224, 98, 126)
PINK_L = (255, 199, 212); LAV = (182, 162, 219); SAGE = (102, 155, 132); WHITE = (255, 255, 255)
SHADOW = (38, 16, 42)


def F(name, size): return ImageFont.truetype(f'{FONTS}/{name}', size)
def FRED6(s): return F('fredoka-latin-600-normal.ttf', s)
def FRED7(s): return F('fredoka-latin-700-normal.ttf', s)
def NUN9(s): return F('nunito-latin-900-normal.ttf', s)
def NUN8(s): return F('nunito-latin-800-normal.ttf', s)


EMOJI_PATHS = ['/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', '/usr/share/fonts/noto/NotoColorEmoji.ttf',
               '/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf']
_ep = next((p for p in EMOJI_PATHS if os.path.exists(p)), None)
if not _ep:
    sys.exit('Noto Color Emoji font not found: run scripts/setup.sh (installs fonts-noto-color-emoji)')
EMOJI_F = ImageFont.truetype(_ep, 109)


class SpecError(Exception):
    pass


# ================================================================ easing
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_out3(x): x = cl(x); return 1 - (1 - x) ** 3
def e_in3(x): x = cl(x); return x ** 3
def e_io(x): x = cl(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def e_back(x, s=1.9): x = cl(x) - 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k


# ================================================================ drawing helpers
SS = 4


def rrect(w, h, r, fill, outline=None, ow=0):
    img = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), r * SS, fill=fill, outline=outline,
                                          width=ow * SS)
    return img.resize((w, h), Image.LANCZOS)


@functools.lru_cache(maxsize=4096)
def pill(w, h, color):
    return rrect(max(2, w), max(2, h), min(h // 2, 26), color + (255,))


def circle(d, fill, ring=None, rw=0):
    img = Image.new('RGBA', (d * SS, d * SS), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    if ring:
        dr.ellipse((0, 0, d * SS - 1, d * SS - 1), fill=ring)
        dr.ellipse((rw * SS, rw * SS, (d - rw) * SS - 1, (d - rw) * SS - 1), fill=fill)
    else:
        dr.ellipse((0, 0, d * SS - 1, d * SS - 1), fill=fill)
    return img.resize((d, d), Image.LANCZOS)


def shadowed(img, blur=16, offset=(0, 10), alpha=0.30, pad=44):
    w, h = img.size
    out = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), SHADOW + (0,))
    sh.putalpha(img.getchannel('A').point(lambda v: int(v * alpha)))
    layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
    layer.paste(sh, (pad + offset[0], pad + offset[1]))
    out.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(img, (pad, pad))
    out.info['pad'] = pad
    return out


@functools.lru_cache(maxsize=256)
def emoji(ch, size):
    img = Image.new('RGBA', (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((100, 100), ch, font=EMOJI_F, embedded_color=True, anchor='mm')
    bb = img.getbbox()
    if not bb: raise SpecError(f'emoji {ch!r} did not render (not in Noto Color Emoji?)')
    img = img.crop(bb)
    return img.resize((size, max(1, round(size * img.height / img.width))), Image.LANCZOS)


def text_img(text, font, fill, stroke=0, stroke_fill=PLUM, pad=0):
    l, t, r, b = font.getbbox(text, stroke_width=stroke, anchor='ls')
    img = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=font, fill=fill, stroke_width=stroke,
                             stroke_fill=stroke_fill, anchor='ls')
    return img


def spaced(draw, x, y, text, font, fill, track):
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor='ls'); x += font.getlength(ch) + track
    return x


def spaced_len(text, font, track): return font.getlength(text) + track * len(text)


def flower(d):
    img = Image.new('RGBA', (d * SS, d * SS), (0, 0, 0, 0)); dr = ImageDraw.Draw(img)
    c = d * SS / 2; R = d * SS / 2
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        px, py = c + 0.48 * R * math.cos(a), c + 0.48 * R * math.sin(a)
        pr = 0.40 * R
        dr.ellipse((px - pr, py - pr, px + pr, py + pr), fill=LAV + (255,))
    dr.ellipse((c - 0.26 * R, c - 0.26 * R, c + 0.26 * R, c + 0.26 * R), fill=PINK_D + (255,))
    return img.resize((d, d), Image.LANCZOS)


def scale_alpha(spr, scale, alpha, rot=0.0):
    s = spr
    if rot: s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.002:
        s = s.resize((max(1, round(s.width * scale)), max(1, round(s.height * scale))), Image.BICUBIC)
    if alpha < 0.999:
        a = (np.asarray(s.getchannel('A'), dtype=np.float32) * alpha).astype(np.uint8)
        s = s.copy(); s.putalpha(Image.fromarray(a))
    return s


def place(canvas, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.004 or scale <= 0.02: return
    s = scale_alpha(spr, scale, alpha, rot)
    x, y = round(cx - s.width / 2), round(cy - s.height / 2)
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(s.width, W - x), min(s.height, H - y)
    if sx1 <= sx0 or sy1 <= sy0: return
    if (sx0, sy0, sx1, sy1) != (0, 0, s.width, s.height): s = s.crop((sx0, sy0, sx1, sy1))
    canvas.alpha_composite(s, (max(0, x), max(0, y)))


# ================================================================ words + time references
words = merge_words(plan['words'])
fixes = {norm_word(k): v for k, v in (SPEC.get('captions', {}).get('fixes') or {}).items()}
for w in words:
    w['n'] = norm_word(w['text'])

shot_starts = {}
for c in plan['clips']:
    if not c.get('endcard'): shot_starts.setdefault(c['shot'], c['out0'] / FPS)


def shot_start(n):
    later = [t for s, t in shot_starts.items() if s >= n]
    if not later: raise SpecError(f'shot {n} is not in the edit (shots: {sorted(shot_starts)})')
    return shot_starts[n] if n in shot_starts else min(later)


def find_phrase(phrase, occ=0):
    toks = [norm_word(x) for x in str(phrase).split()]
    hits = [i for i in range(len(words) - len(toks) + 1) if [w['n'] for w in words[i:i + len(toks)]] == toks]
    if len(hits) <= occ:
        near = difflib.get_close_matches(toks[0], sorted({w['n'] for w in words}), n=5)
        raise SpecError(f'word {phrase!r} occ {occ} not found ({len(hits)} occurrence(s)); close: {near}')
    i = hits[occ]
    return words[i:i + len(toks)]


DEF_OFF = {'in': -0.06, 'out': 0.10, 'at': 0.0}


def T(ref, kind='in'):
    """Resolve a time reference to seconds on the edited timeline. See references/graphics-spec.md."""
    if ref is None: return None
    if isinstance(ref, (int, float)): return float(ref)
    if isinstance(ref, str):
        if ref in ('end', 'speech_end'): return END_T
        ref = {'word': ref}
    off = ref.get('offset')
    if 'min' in ref: return min(T(r, kind) for r in ref['min']) + (off or 0)
    if 'max' in ref: return max(T(r, kind) for r in ref['max']) + (off or 0)
    if 'word' in ref:
        edge = ref.get('edge', 'end' if kind == 'out' else 'start')
        ws = find_phrase(ref['word'], ref.get('occ', 0))
        return (ws[-1]['t1'] if edge == 'end' else ws[0]['t0']) + (DEF_OFF[kind] if off is None else off)
    if 'shot' in ref: return shot_start(ref['shot']) + (off or 0)
    if 't' in ref: return float(ref['t']) + (off or 0)
    raise SpecError(f'bad time reference {ref!r}')


SFX = []  # (time, kind)


# ================================================================ generic animated element
class El:
    def __init__(self, spr, cx, cy, t_in, t_out, d_in=0.30, d_out=0.20, anim='pop', rot=0.0, sfx='pop',
                 name='', group=None):
        self.spr, self.cx, self.cy, self.t_in, self.t_out = spr, cx, cy, t_in, t_out
        self.d_in, self.d_out, self.anim, self.rot = d_in, d_out, anim, rot
        self.name, self.group = name, group
        if sfx and sfx != 'none': SFX.append((t_in, sfx))
        s = spr(t_in + d_in) if callable(spr) else spr
        pad = s.info.get('pad', 0) if s is not None else 0
        self.box = (cx - s.width / 2 + pad, cy - s.height / 2 + pad, cx + s.width / 2 - pad,
                    cy + s.height / 2 - pad) if s is not None else (cx, cy, cx, cy)
        if t_out <= t_in:
            WARN.append(f'{name}: leaves ({t_out:.2f}s) before it enters ({t_in:.2f}s)')

    def draw(self, canvas, t):
        if t < self.t_in or t > self.t_out + self.d_out: return
        p = (t - self.t_in) / self.d_in
        q = cl((t - self.t_out) / self.d_out) if t > self.t_out else 0.0
        dx = dy = 0.0; scale = 1.0; alpha = 1.0
        if self.anim == 'pop':
            scale = 0.45 + 0.55 * e_back(p); alpha = cl(p * 3)
        elif self.anim == 'slide':
            dx = -110 * (1 - e_out3(p)); alpha = e_out3(p * 1.3)
        elif self.anim == 'rise':
            dy = 46 * (1 - e_out3(p)); alpha = e_out3(p * 1.2); scale = 0.94 + 0.06 * e_out3(p)
        if q > 0:
            alpha *= 1 - e_in3(q) if self.anim != 'slide' else 1 - q
            if self.anim == 'slide': dx -= 70 * e_in3(q)
            else: scale *= 1 - 0.18 * e_in3(q)
        spr = self.spr(t) if callable(self.spr) else self.spr
        if spr is not None:
            place(canvas, spr, self.cx + dx, self.cy + dy, scale, alpha, self.rot)


ELEMENTS, WARN = [], []


# ================================================================ hook title
hook_spec = SPEC.get('hook')
HOOK_N = 0
hook_cue = None
if hook_spec:
    HOOK_N = int(hook_spec.get('words', len(hook_spec.get('display', []))))
    hook = words[:HOOK_N]
    disp = hook_spec.get('display') or [w['text'].rstrip('.,;:') for w in hook]
    if not hook_spec.get('display') and disp: disp[0] = disp[0][:1].upper() + disp[0][1:]
    if len(disp) != HOOK_N: raise SpecError('hook.display must have one entry per hook word')
    pink_from = hook_spec.get('pink_from', HOOK_N - 2 if HOOK_N >= 4 else HOOK_N - 1)
    size = 104
    lines = hook_spec.get('lines')
    if not lines:
        if HOOK_N <= 3: lines = [list(range(HOOK_N))]
        else:  # two lines, as balanced as possible
            f = FRED7(size)
            wd = [f.getlength(x) for x in disp]
            best = min(range(1, HOOK_N), key=lambda k: abs(sum(wd[:k]) - sum(wd[k:])))
            lines = [list(range(best)), list(range(best, HOOK_N))]
    SP = 30
    while size > 60 and max(sum(FRED7(size).getlength(disp[i]) for i in ln) + SP * (len(ln) - 1)
                            for ln in lines) > 980:
        size -= 4
    HF = FRED7(size); k_sz = size / 104
    hook_out = T(hook_spec['out'], 'out') if hook_spec.get('out') is not None else (
        words[HOOK_N]['t0'] - 0.16 if HOOK_N < len(words) else SPEECH_END)
    line1_right = W / 2
    for li, idxs in enumerate(lines):
        widths = [HF.getlength(disp[i]) for i in idxs]
        total = sum(widths) + SP * (len(idxs) - 1)
        x = W / 2 - total / 2
        cy = 400 + li * 128 * k_sz
        for i, wdt in zip(idxs, widths):
            im = text_img(disp[i], HF, PINK_L if i >= pink_from else WHITE, stroke=10, pad=6)
            spr = shadowed(im, blur=12, offset=(0, 8), alpha=0.55, pad=30)
            ELEMENTS.append(El(spr, x + wdt / 2, cy, hook[i]['t0'] - 0.05, hook_out, d_in=0.24, d_out=0.14,
                               sfx='pop' if i in (0, pink_from) else None, name=f'hook:{disp[i]}', group='hook'))
            if li == 0: line1_right = x + wdt
            x += wdt + SP
    if hook_spec.get('emoji'):
        ew = hook_spec.get('emoji_word', pink_from)
        ELEMENTS.append(El(shadowed(emoji(hook_spec['emoji'], 120), blur=10, alpha=0.35, pad=24),
                           min(line1_right + 82, W - 84), 400 - 82, hook[ew]['t0'] + 0.02, hook_out,
                           d_in=0.30, d_out=0.14, rot=-12, sfx=None, name='hook:emoji', group='hook'))
    hook_cue = (hook[0]['t0'], ' '.join(disp))


# ================================================================ captions
cap_spec = SPEC.get('captions', {})
EMPH_W, EMPH_P = set(), []
for e in cap_spec.get('emphasis', []):
    toks = [norm_word(x) for x in e.split()]
    (EMPH_P.append(toks) if len(toks) > 1 else EMPH_W.add(toks[0]))
CAP_F = NUN9(70)
CAP_STROKE = 8
CAP_Y = 1325
CAP_MAXW = 930
ASC, DESC = CAP_F.getmetrics()
CAP_TOP = CAP_F.getbbox('H', anchor='ls')[1]

caps = words[HOOK_N:]
for i, w in enumerate(caps):
    d = fixes.get(w['n'], w['text'])
    d = d.replace("'", '’').rstrip('.,;:')
    w['disp'] = d
    w['emph'] = w['n'] in EMPH_W
if caps and not hook_spec: caps[0]['disp'] = caps[0]['disp'][:1].upper() + caps[0]['disp'][1:]
for toks in EMPH_P:
    for i in range(len(caps) - len(toks) + 1):
        if [w['n'] for w in caps[i:i + len(toks)]] == toks:
            for w in caps[i:i + len(toks)]: w['emph'] = True

WEAK = {'a', 'an', 'the', 'and', 'to', 'as', 'for', 'your', 'of', 'my', 'what', 'you', 'is', 'it', 'so', 'but',
        'that', 'in', 'on', 'at', 'with', 'or', 'if', 'be', 'are', 'i', 'we', 'our', 'this', 'its', 'it’s', 'from',
        'before', 'after', 'about', 'around', 'into', 'than', 'by', 'their', 'his', 'her', 'very', 'more'}
BREAK_BEFORE = {'and', 'but', 'so', 'because', 'before', 'after', 'when', 'if', 'with', 'or', 'which', 'that',
                'to', 'like', 'until', 'while'}


def cw(ws): return sum(CAP_F.getlength(x['disp']) for x in ws) + 22 * (len(ws) - 1)
def cc(ws): return len(''.join(x['disp'] for x in ws))
def fits(g): return cw(g) <= CAP_MAXW and cc(g) <= 22 and len(g) <= 5


def group_cost(g, nxt, phrase_len):
    if not fits(g): return 1e9
    c = 2.0 + abs(cc(g) - 14) / 6
    if g[-1]['n'] in WEAK: c += 4
    if len(g) == 1 and phrase_len > 1: c += 1.5 if g[0]['emph'] else 2.5
    if nxt is not None and nxt['n'] in BREAK_BEFORE: c -= 0.8
    return c


def split_phrase(ph):
    n = len(ph)
    best = [0.0] + [1e18] * n; back = [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(max(0, j - 5), j):
            c = best[i] + group_cost(ph[i:j], ph[j] if j < n else None, n)
            if c < best[j]: best[j], back[j] = c, i
    out, j = [], n
    while j > 0:
        out.append(ph[back[j]:j]); j = back[j]
    return out[::-1]


def auto_groups(ws):
    phrases, cur = [], []
    for w in ws:
        if cur and (cur[-1]['text'][-1:] in '.,?!;:' or w['t0'] - cur[-1]['t1'] > 0.35):
            phrases.append(cur); cur = []
        cur.append(w)
    if cur: phrases.append(cur)
    return [g for ph in phrases for g in split_phrase(ph)]


sizes = cap_spec.get('groups')
if sizes:
    if sum(sizes) != len(caps):
        raise SpecError(f'captions.groups adds up to {sum(sizes)} words but there are {len(caps)} caption words')
    chunks, i = [], 0
    for n_ in sizes:
        chunks.append(caps[i:i + n_]); i += n_
else:
    chunks = auto_groups(caps) if caps else []
for c in chunks:
    if cw(c) > CAP_MAXW: WARN.append(f'caption too wide ({cw(c):.0f}px > {CAP_MAXW}): ' + ' '.join(x['disp'] for x in c))


class Chunk:
    PAD = 46; SPACE = 22

    def __init__(self, ws):
        self.ws = ws
        widths = [CAP_F.getlength(w['disp']) for w in ws]
        total = sum(widths) + self.SPACE * (len(ws) - 1)
        line_h = ASC + DESC - 8
        self.size = (int(total + 2 * self.PAD), int(line_h + 2 * self.PAD))
        base_y = self.PAD + ASC - 4
        txt = Image.new('RGBA', self.size, (0, 0, 0, 0)); shd = Image.new('RGBA', self.size, (0, 0, 0, 0))
        dt, ds = ImageDraw.Draw(txt), ImageDraw.Draw(shd)
        self.rects, self.white = [], []
        x = self.PAD
        for w, wd in zip(ws, widths):
            dt.text((x, base_y), w['disp'], font=CAP_F, fill=PINK_L if w['emph'] else WHITE,
                    stroke_width=CAP_STROKE, stroke_fill=PLUM, anchor='ls')
            ds.text((x, base_y + 7), w['disp'], font=CAP_F, fill=SHADOW + (150,), stroke_width=CAP_STROKE,
                    stroke_fill=SHADOW + (150,), anchor='ls')
            self.rects.append((x - 16, base_y + CAP_TOP - 15, x + wd + 16, base_y + 20))
            wi = Image.new('RGBA', self.size, (0, 0, 0, 0))
            ImageDraw.Draw(wi).text((x, base_y), w['disp'], font=CAP_F, fill=WHITE, stroke_width=CAP_STROKE,
                                    stroke_fill=PLUM, anchor='ls')
            bb = (int(x - 20), 0, int(x + wd + 20), self.size[1])
            self.white.append((wi.crop(bb), bb[:2]))
            x += wd + self.SPACE
        self.txt, self.shd = txt, shd.filter(ImageFilter.GaussianBlur(9))
        self.t_in = ws[0]['t0'] - 0.06

    def draw(self, canvas, t):
        tail = 0.12 if self.fade_out else 0.0
        if not (self.t_in <= t < self.t_out + tail): return
        p = (t - self.t_in) / 0.16
        scale = 0.84 + 0.16 * e_back(p, 2.2); alpha = cl(p * 2.5)
        if t >= self.t_out and self.fade_out: alpha *= 1 - (t - self.t_out) / 0.12
        spr = self.shd.copy()
        act = max([i for i, w in enumerate(self.ws) if w['t0'] - 0.03 <= t] or [-1])
        if act >= 0:
            r1 = self.rects[act]
            if act > 0:
                r0 = self.rects[act - 1]
            else:
                cx, cy = (r1[0] + r1[2]) / 2, (r1[1] + r1[3]) / 2
                r0 = (cx - 10, cy - 10, cx + 10, cy + 10)
            k = e_out3((t - (self.ws[act]['t0'] - 0.03)) / 0.12)
            r = [lerp(a, b, k) for a, b in zip(r0, r1)]
            bump = 1 + 0.07 * (1 - e_out3((t - self.ws[act]['t0']) / 0.2))
            cx, cy = (r[0] + r[2]) / 2, (r[1] + r[3]) / 2
            w2, h2 = (r[2] - r[0]) * bump / 2, (r[3] - r[1]) * bump / 2
            spr.alpha_composite(pill(int(2 * w2), int(2 * h2), PINK_D), (int(cx - w2), int(cy - h2)))
        spr.alpha_composite(self.txt)
        if act >= 0:
            im, pos = self.white[act]
            spr.alpha_composite(im, pos)
        place(canvas, spr, W / 2, CAP_Y, scale, alpha)


CHUNKS = [Chunk(c) for c in chunks]
for i, ch in enumerate(CHUNKS):
    nxt = CHUNKS[i + 1].t_in if i + 1 < len(CHUNKS) else None
    ch.fade_out = not (nxt is not None and nxt - ch.ws[-1]['t1'] < 0.6)
    ch.t_out = min(ch.ws[-1]['t1'] + 0.25 if ch.fade_out else nxt, SPEECH_END)


# ================================================================ element builders
def chip(label, emo=None, font=None, w=None, h=96):
    font = font or FRED6(46)
    tw = font.getlength(label)
    ex = 30 + 58 + 18 if emo else 34
    w = w or int(ex + tw + 34)
    img = rrect(w, h, h // 2, CREAM + (250,))
    if emo:
        e = emoji(emo, 56)
        img.alpha_composite(e, (28, (h - e.height) // 2))
    ImageDraw.Draw(img).text((ex - 2 if emo else ex, h / 2 + 16), label, font=font, fill=PLUM, anchor='ls')
    return shadowed(img, blur=14, offset=(0, 8), alpha=0.28, pad=36)


def b_name_tag(s, nm):
    f1, f2 = FRED6(58), NUN8(31)
    t1, t2 = s.get('title', 'Dr. Shreeja'), s.get('subtitle', 'DOCTOR  &  MOTHER')
    w = int(170 + max(f1.getlength(t1), spaced_len(t2, f2, 2)) + 44)
    img = rrect(w, 158, 40, CREAM + (250,))
    img.alpha_composite(circle(110, (247, 233, 238, 255)), (26, 24))
    img.alpha_composite(flower(84), (39, 37))
    d = ImageDraw.Draw(img)
    d.text((160, 80), t1, font=f1, fill=PLUM, anchor='ls')
    spaced(d, 162, 124, t2, f2, PINK_D, 2)
    nt = shadowed(img)
    return [El(nt, 60 + nt.width / 2 - 44, s.get('y', 300), T(s['in'], 'in'), T(s['out'], 'out'), d_in=0.42,
               d_out=0.26, anim='slide', sfx=s.get('sfx', 'swish'), name=nm)]


def calendar_icon(number):
    cal = Image.new('RGBA', (150, 150), (0, 0, 0, 0))
    cal.alpha_composite(rrect(150, 142, 30, WHITE + (255,), outline=(236, 214, 222, 255), ow=3), (0, 8))
    cal.alpha_composite(rrect(150, 50, 26, PINK_D + (255,)).crop((0, 0, 150, 40)), (0, 8))
    for rx in (38, 104):
        cal.alpha_composite(rrect(12, 30, 6, PLUM + (255,)), (rx, 0))
    f = FRED7(84)
    while f.getlength(str(number)) > 130 and f.size > 40: f = FRED7(f.size - 6)
    ImageDraw.Draw(cal).text((75, 132), str(number), font=f, fill=PLUM, anchor='ms')
    return cal


def b_stat_card(s, nm):
    big, small = s.get('big', ''), s.get('small', '')
    fb, fs = FRED7(86), NUN8(36)
    icon = s.get('icon', 'calendar' if 'number' in s else None)
    tx = 214 if icon else 50
    w = max(660, int(tx + max(fb.getlength(big), fs.getlength(small)) + 56))
    img = rrect(w, 212, 44, CREAM + (250,))
    if icon == 'calendar':
        img.alpha_composite(calendar_icon(s.get('number', '')), (34, 30))
    elif icon:
        img.alpha_composite(circle(150, (247, 233, 238, 255)), (34, 31))
        e = emoji(icon, 92); img.alpha_composite(e, (34 + 75 - e.width // 2, 106 - e.height // 2))
    d = ImageDraw.Draw(img)
    d.text((tx, 112 if small else 132), big, font=fb, fill=PLUM, anchor='ls')
    if small: d.text((tx + 4, 166), small, font=fs, fill=PINK_D, anchor='ls')
    return [El(shadowed(img), s.get('x', W / 2), s.get('y', 330), T(s['in'], 'in'), T(s['out'], 'out'),
               d_in=0.34, d_out=0.22, sfx=s.get('sfx', 'pop'), name=nm)]


def b_chips(s, nm):
    items = s['items']; y = s.get('y', 330); t_out = T(s['out'], 'out')
    sprs = [chip(it['label'], it.get('emoji')) for it in items]
    vis = [sp.width - 72 for sp in sprs]
    if len(items) == 2:
        d = max(190, (vis[0] + vis[1]) / 4 + 12); xs = [W / 2 - d, W / 2 + d]
    else:
        tot = sum(vis) + 24 * (len(vis) - 1); x = W / 2 - tot / 2; xs = []
        for v in vis: xs.append(x + v / 2); x += v + 24
        if tot > W - 60: WARN.append(f'{nm}: chips row is {tot:.0f}px wide; use chip_grid for more items')
    return [El(sp, it.get('x', x_), y, T(it['in'], 'in'), t_out, d_in=0.3, sfx=s.get('sfx', 'pop'),
               name=f'{nm}:{it["label"]}', group=nm) for it, sp, x_ in zip(items, sprs, xs)]


def b_chip_grid(s, nm):
    items = s['items']; y0 = s.get('y', 262); t_out = T(s['out'], 'out')
    els = []
    for k, it in enumerate(items):
        col, row = k % 2, k // 2
        f = FRED6(42)
        while f.getlength(it['label']) > 470 - 106 - 30 and f.size > 30: f = FRED6(f.size - 2)
        x = (300 if col == 0 else 780) if not (k == len(items) - 1 and len(items) % 2) else W / 2
        els.append(El(chip(it['label'], it.get('emoji'), font=f, w=470, h=94), x, y0 + row * 116,
                      T(it['in'], 'in'), t_out + 0.03 * k, d_in=0.3, d_out=0.2, sfx=s.get('sfx', 'pop'),
                      name=f'{nm}:{it["label"]}', group=nm))
    return els


def b_timeline(s, nm):
    nodes = s['nodes']
    if not 2 <= len(nodes) <= 4: raise SpecError('timeline needs 2-4 nodes')
    TW, TH = 940, 300
    xs = [150 + i * (640 / (len(nodes) - 1)) for i in range(len(nodes))]
    ts = [T(n['at'], 'at') for n in nodes]
    base = rrect(TW, TH, 46, CREAM + (250,))
    d = ImageDraw.Draw(base)
    title = s.get('title', '')
    if title:
        spaced(d, TW / 2 - spaced_len(title, NUN9(30), 3) / 2, 72, title, NUN9(30), PINK_D, 3)
    d.rounded_rectangle((xs[0], 146, xs[-1], 158), 6, fill=(236, 222, 228))
    node_shadow = shadowed(circle(46, PINK_D + (255,), ring=WHITE + (255,), rw=8), blur=6, offset=(0, 3),
                           alpha=0.25, pad=12)
    lf = FRED6(46 if len(nodes) <= 3 else 38)
    labels = [text_img(n['label'], lf, PLUM, pad=4) for n in nodes]

    def render(t):
        img = base.copy(); dd = ImageDraw.Draw(img)
        x_end = xs[0]
        for i in range(1, len(xs)):
            k = e_io((t - (ts[i] - 0.22)) / 0.22)
            if k > 0: x_end = lerp(xs[i - 1], xs[i], k)
        if t >= ts[0] and x_end > xs[0]:
            dd.rounded_rectangle((xs[0], 146, x_end, 158), 6, fill=PINK_D)
        for nx, nt_, lbl in zip(xs, ts, labels):
            p = (t - nt_ + 0.04) / 0.28
            if p <= 0: continue
            sp = scale_alpha(node_shadow, 0.3 + 0.7 * e_back(p, 2.4), cl(p * 3))
            img.alpha_composite(sp, (int(nx - sp.width / 2), int(152 - sp.height / 2)))
            ls = scale_alpha(lbl, 1.0, e_out3(p))
            img.alpha_composite(ls, (int(nx - ls.width / 2), int(222 + 30 * (1 - e_out3(p)) - ls.height / 2)))
        return shadowed(img)
    for t_ in ts: SFX.append((t_, 'tick'))
    return [El(render, W / 2, s.get('y', 330), T(s['in'], 'in'), T(s['out'], 'out'), d_in=0.32, d_out=0.22,
               sfx=s.get('sfx', 'pop'), name=nm)]


def b_sticker(s, nm):
    f = FRED7(50); label = s['text']
    tw = f.getlength(label)
    emo = s.get('emoji')
    w, h = int(tw + 60 + (64 if emo else 0)), 98
    img = rrect(w, h, 49, PINK_D + (255,))
    ImageDraw.Draw(img).text((32, 66), label, font=f, fill=WHITE, anchor='ls')
    if emo:
        e = emoji(emo, 50); img.alpha_composite(e, (int(32 + tw + 14), (h - e.height) // 2))
    return [El(shadowed(img, blur=14, offset=(0, 8), alpha=0.32, pad=36), s.get('x', W / 2), s.get('y', 548),
               T(s['in'], 'in'), T(s['out'], 'out'), d_in=0.32, d_out=0.2, rot=s.get('rot', -3.5),
               sfx=s.get('sfx', 'pop'), name=nm)]


def b_pill(s, nm):
    return [El(chip(s['text'], s.get('emoji'), font=FRED6(50), h=104), s.get('x', W / 2), s.get('y', 270),
               T(s['in'], 'in'), T(s['out'], 'out'), d_in=0.32, sfx=s.get('sfx', 'pop'), name=nm)]


def step_tile(n, label, w):
    h = 118
    img = rrect(w, h, 34, CREAM + (250,))
    img.alpha_composite(circle(56, PINK_D + (255,)), (24, (h - 56) // 2))
    d = ImageDraw.Draw(img)
    d.text((52, h / 2 + 11), str(n), font=NUN9(32), fill=WHITE, anchor='ms')
    d.text((96, h / 2 + 16), label, font=FRED6(46), fill=PLUM, anchor='ls')
    return shadowed(img, blur=14, offset=(0, 8), alpha=0.28, pad=36)


def b_steps(s, nm):
    items = s['items']; t_out = T(s['out'], 'out')
    w = max([300] + [int(96 + FRED6(46).getlength(it['label']) + 30) for it in items])
    step = w + 35
    x0 = W / 2 - step * (len(items) - 1) / 2
    if step * len(items) - 35 > W - 40: WARN.append(f'{nm}: step tiles are too wide for the frame; shorten labels')
    return [El(step_tile(k + 1, it['label'], w), x0 + step * k, s.get('y', 425), T(it['in'], 'in'),
               t_out + 0.03 * k, d_in=0.3, anim='rise', sfx=s.get('sfx', 'pop'), name=f'{nm}:{it["label"]}',
               group=nm) for k, it in enumerate(items)]


def b_test_strip(s, nm):
    bars = [T(b, 'at') for b in s.get('bars', ['two', 'lines'])]
    w, h = 600, 158
    base = rrect(w, h, 79, WHITE + (252,), outline=(232, 214, 222, 255), ow=4)
    base.alpha_composite(circle(54, (243, 228, 236, 255)), (60, (h - 54) // 2))
    base.alpha_composite(rrect(300, 92, 30, (250, 240, 244, 255), outline=(236, 214, 222, 255), ow=3),
                         (210, (h - 92) // 2))
    offs = [-52, 52] if len(bars) == 2 else [0]

    def render(t):
        img = base.copy()
        for k, tt in enumerate(bars[:2]):
            p = e_out3((t - tt + 0.02) / 0.22)
            if p <= 0: continue
            bh = 64 * p
            bar = rrect(24, max(2, int(bh)), 12, PINK_D + (255,))
            img.alpha_composite(bar, (int(360 + offs[k] - 12), int(h / 2 - bh / 2)))
        return shadowed(img)
    for tt in bars: SFX.append((tt, 'tick'))
    t_in = T(s['in'], 'in') if 'in' in s else bars[0] - 0.16
    return [El(render, W / 2, s.get('y', 330), t_in, T(s.get('out', 'end'), 'out'), d_in=0.3,
               sfx=s.get('sfx', 'pop'), name=nm)]


def b_emoji(s, nm):
    spr = shadowed(emoji(s['char'], s.get('size', 140)), blur=10, alpha=0.35, pad=24)
    return [El(spr, s.get('x', W / 2), s.get('y', 330), T(s['in'], 'in'), T(s['out'], 'out'), d_in=0.30,
               d_out=0.18, rot=s.get('rot', 0), sfx=s.get('sfx', 'pop'), name=nm)]


BUILDERS = dict(name_tag=b_name_tag, stat_card=b_stat_card, chips=b_chips, chip_grid=b_chip_grid,
                timeline=b_timeline, sticker=b_sticker, pill=b_pill, steps=b_steps, test_strip=b_test_strip,
                emoji=b_emoji)

try:
    for k, s in enumerate(SPEC.get('elements', [])):
        typ = s.get('type')
        if typ not in BUILDERS: raise SpecError(f'unknown element type {typ!r}; known: {", ".join(BUILDERS)}')
        ELEMENTS += BUILDERS[typ](s, f'{k}:{typ}')
except (SpecError, KeyError) as ex:
    sys.exit(f'SPEC ERROR: {ex}')

# ---------------------------------------------------------------- layout sanity checks
non_hook = [e for e in ELEMENTS if e.group != 'hook']
for i, a in enumerate(non_hook):
    if a.box[3] > CAP_Y - 90:
        WARN.append(f'{a.name}: reaches y={a.box[3]:.0f}, into the caption area (captions sit around y={CAP_Y})')
    for b in non_hook[i + 1:]:
        if a.group and a.group == b.group: continue
        t_ov = min(a.t_out, b.t_out) - max(a.t_in, b.t_in)
        x_ov = min(a.box[2], b.box[2]) - max(a.box[0], b.box[0])
        y_ov = min(a.box[3], b.box[3]) - max(a.box[1], b.box[1])
        if t_ov > 0.05 and x_ov > 10 and y_ov > 10:
            WARN.append(f'OVERLAP {a.name} and {b.name} for {t_ov:.2f}s')
if hook_spec:
    h_out = max(e.t_out for e in ELEMENTS if e.group == 'hook')
    for e in non_hook:
        if e.t_in < h_out and e.box[1] < 600:
            WARN.append(f'{e.name} enters at {e.t_in:.2f}s while the hook title is still up (until {h_out:.2f}s)')


# ================================================================ wipe into the end card
WIPE_T = SPEECH_END
if HAS_CARD: SFX.append((WIPE_T - 0.26, 'whoosh'))


def draw_wipe(canvas, t):
    if not HAS_CARD: return
    dr = None
    for k, (col, t0) in enumerate(((PINK_D, WIPE_T - 0.24), (PINK, WIPE_T - 0.19))):
        tin = e_io((t - t0) / 0.19)
        tout = e_io((t - (WIPE_T + 0.02 + 0.05 * k)) / 0.26)
        if tin <= 0 or tout >= 1: continue
        y0 = -H + H * tin + H * tout
        if dr is None: dr = ImageDraw.Draw(canvas)
        dr.rectangle((k * W // 2, int(y0), (k + 1) * W // 2, int(y0 + H)), fill=col + (255,))


def render(t):
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if t < SPEECH_END or not HAS_CARD:
        if t < SPEECH_END:
            for ch in CHUNKS: ch.draw(canvas, t)
        for el in ELEMENTS: el.draw(canvas, t)
    draw_wipe(canvas, t)
    return canvas


# ================================================================ SRT
def ts(t):
    ms = int(round(max(0, t) * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(path):
    cues = []
    if hook_cue: cues.append([hook_cue[0] - 0.05, None, hook_cue[1]])
    for ch in CHUNKS:
        txt = ' '.join(w['disp'] for w in ch.ws)
        cues.append([ch.t_in + 0.01, ch.t_out + (0.12 if ch.fade_out else 0), txt])
    if hook_cue and len(cues) > 1: cues[0][1] = cues[1][0]
    elif hook_cue: cues[0][1] = SPEECH_END
    out = []
    for i, (a, b, txt) in enumerate(cues):
        txt = txt[0].upper() + txt[1:] if txt else txt
        out.append(f'{i + 1}\n{ts(a)} --> {ts(b)}\n{txt}\n')
    open(path, 'w').write('\n'.join(out))


srt_path = ARGS.srt or re.sub(r'\.mp4$', '', ARGS.out) + '-captions.srt'


def report():
    print('caption groups:')
    print('  ' + ' | '.join(' '.join(w['disp'] for w in c.ws) for c in CHUNKS))
    print('  sizes:', [len(c.ws) for c in CHUNKS])
    print('elements (in -> out, seconds):')
    hk = [e for e in ELEMENTS if e.group == 'hook']
    if hk:
        print(f'  {min(e.t_in for e in hk):6.2f} -> {max(e.t_out for e in hk):6.2f}  hook: {hook_cue[1]}')
    for e in sorted((e for e in ELEMENTS if e.group != 'hook'), key=lambda e: e.t_in):
        print(f'  {e.t_in:6.2f} -> {min(e.t_out, END_T):6.2f}  {e.name}')
    print(f'speech ends {SPEECH_END:.2f}s, total {TOTAL / FPS:.2f}s, end card: '
          + (plan['endcard']['name'] if HAS_CARD else 'none'))
    for w_ in WARN: print('WARNING:', w_)


# ================================================================ SFX synthesis
SR = 48000
rng = np.random.default_rng(7)


def s_pop(f0=1250, f1=560, dur=0.075, amp=0.075):
    t = np.arange(int(dur * SR)) / SR
    f = f0 * (f1 / f0) ** (t / dur); ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.0015) * np.exp(-t / 0.02)
    return amp * (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env


def s_whoosh(dur=0.42, amp=0.07):
    n = int(dur * SR); x = rng.standard_normal(n)
    a = np.linspace(0.02, 0.35, n) ** 1.5
    y = np.zeros(n); acc = 0.0
    for i in range(n): acc += a[i] * (x[i] - acc); y[i] = acc
    y = y - 0.6 * np.convolve(y, np.ones(40) / 40, mode='same')
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return amp * y / (np.abs(y).max() + 1e-9) * env


def s_swish(): return s_whoosh(0.30, 0.045)
def s_tick(): return s_pop(2200, 1400, 0.045, 0.05)


KIND = {'pop': s_pop, 'whoosh': s_whoosh, 'swish': s_swish, 'tick': s_tick}


def build_audio():
    voice = np.load(f'{WORK}/voice.npy')
    sfx = np.zeros(len(voice), np.float32)
    for t, kind in SFX:
        s = KIND[kind]().astype(np.float32); i = int(t * SR)
        if i < 0 or i >= len(sfx): continue
        e = min(len(sfx), i + len(s)); sfx[i:e] += s[:e - i]
    pcm = (np.clip(voice + sfx[:, None], -1, 1) * 32767).astype(np.int16)
    with wave.open(f'{WORK}/mix.wav', 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())


# ================================================================ main
report()
write_srt(srt_path)
print('srt ->', srt_path)
if ARGS.dry:
    sys.exit(0)

if ARGS.preview:
    times = [float(x) for x in ARGS.preview.split(',') if x.strip()]
    tiles = []
    for t in times:
        fr = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', f'{WORK}/base.mp4', '-frames:v', '1',
                             '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        if len(fr) < W * H * 3: continue
        base = Image.frombuffer('RGB', (W, H), fr, 'raw', 'RGB', 0, 1).convert('RGBA')
        base.alpha_composite(render(t))
        im = base.convert('RGB'); im.save(f'{WORK}/prev_{t:06.2f}.jpg', quality=88)
        th = im.resize((270, 480), Image.LANCZOS)
        ImageDraw.Draw(th).text((8, 8), f'{t:.2f}s', fill=(255, 255, 0), font=NUN9(28), stroke_width=3,
                                stroke_fill=(0, 0, 0))
        tiles.append(th)
    if tiles:
        cols = min(6, len(tiles)); rows = math.ceil(len(tiles) / cols)
        sheet = Image.new('RGB', (cols * 270, rows * 480), (0, 0, 0))
        for i, th in enumerate(tiles): sheet.paste(th, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(f'{WORK}/previews.jpg', quality=85)
        print('previews ->', f'{WORK}/previews.jpg')
    sys.exit(0)

build_audio()
meas = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{WORK}/mix.wav', '-af',
                       'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                      capture_output=True, text=True).stderr
m = json.loads(meas[meas.rindex('{'):meas.rindex('}') + 1])
LN = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
enc = subprocess.Popen([
    'ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/base.mp4',
    '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-i', f'{WORK}/mix.wav',
    '-filter_complex', '[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v];'
                       f'[2:a]{LN},aresample=48000[a]',
    '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high',
    '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', ARGS.out],
    stdin=subprocess.PIPE)
for k in range(TOTAL):
    enc.stdin.write(render(k / FPS).tobytes())
    if k % 150 == 0: print('gfx frame', k, '/', TOTAL, flush=True)
enc.stdin.close(); enc.wait()
print('done', ARGS.out)
