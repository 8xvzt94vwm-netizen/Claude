#!/usr/bin/env python3
"""Step 5: Dr Meet Desai house style - "Editorial Depth". Composites the final reel over base.mp4.

  gfx.py WORKDIR SPEC.json OUT.mp4 [--dry] [--preview 1.5,3.2,...] [--srt OUT.srt]

  --dry       resolve the spec, print caption groups, layout and warnings, write the SRT; no rendering
  --preview   render stills WORKDIR/prev_<t>.jpg and a tiled WORKDIR/previews.jpg
Without flags: full render to OUT.mp4 (+ OUT-captions.srt) and a face-guard report.

The look is fixed here on purpose; spec.json only says WHAT to show and WHEN (references/graphics-spec.md).

Layers, back to front:
  base.mp4 (graded, grained footage)
  DEPTH   giant serif titles standing BEHIND Meet: a person matte (seg.py) plus a face ellipse occlude them
  PAGE    a warm-ink page rising from the bottom (opaque when the source has burned-in graphics)
  FRONT   editorial captions (ghost words that light up), index lists, ticker, strike, quote, stat, label, image
  ENDING  the last frame is snapped into a photo print that slides away to reveal the series end card

FACE GUARD (never negotiable): Meet's face is tracked on every output frame (faces.json mapped through
framing.json). Front elements are laid out below the face keep-out zone, and after drawing, the alpha of the
whole FRONT layer is forced to zero inside the keep-out rectangle; depth titles are cut by the person matte
and a face ellipse. Every frame is checked and the render reports any pixel of graphics inside the face box.
"""
import argparse, functools, json, math, os, re, subprocess, sys, wave
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import Timeline, SpecError, norm_word, face_track, keepout_boxes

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
FR = json.load(open(f'{WORK}/framing.json'))
FRAMING = FR['frames']
faces = json.load(open(f'{WORK}/faces.json'))
scenes = plan.get('scenes')
if scenes is None:
    scenes = json.load(open(f'{WORK}/analysis.json'))['scenes']
FPS, TOTAL = plan['fps'], plan['total_frames']
W, H = 1080, 1920
tl = Timeline(plan)
SPEECH_END = tl.speech_end
KS = plan['speech_end_frame']                 # first frame after speech (end card starts here)
HAS_CARD = bool(plan.get('endcard'))
if len(FRAMING) != TOTAL:
    sys.exit('framing.json does not match plan.json - re-run base.py after plan.py')

TRACK = face_track(plan, FRAMING, faces, scenes)          # per frame (cx, cy, w, ok, dx) in output px
KO = keepout_boxes(TRACK, FPS, ax=0.80, up=1.00, down=0.80)

# ================================================================ house style (do not change per episode)
CREAM = (250, 243, 232); CORAL = (219, 142, 94); CORAL_L = (238, 176, 136); INK = (17, 15, 14)
TOP_SAFE = 96            # nothing above this (phone status / Reels header)
COL_X = 112              # the editorial column: captions and front graphics share this left edge
RIGHT_X = 935            # keep clear of the Reels right-hand buttons
CAP_BASE = 1548          # baseline of the last caption line
CAP_LH = 90
CAP_F, EMPH_F = 70, 76
CAP_MAXW = RIGHT_X - COL_X
GHOST = 0.30             # upcoming words wait at 30% and light up as they are spoken
BAND_MIN, BAND_MAX = 1125, 1368   # front graphics live here: below the face zone, above the captions


@functools.lru_cache(maxsize=None)
def FONT(name, size): return ImageFont.truetype(f'{FONTS}/{name}', max(8, int(size)))
def BOLD(s): return FONT('libre-baskerville-700-normal.ttf', s)
def BOLDI(s): return FONT('libre-baskerville-700-italic.ttf', s)
def REG(s): return FONT('libre-baskerville-400-normal.ttf', s)
def ITAL(s): return FONT('libre-baskerville-400-italic.ttf', s)


def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_expo(x): x = cl(x); return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
def e_out3(x): x = cl(x); return 1 - (1 - x) ** 3
def e_in3(x): x = cl(x); return x ** 3
def e_io(x): x = cl(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def lerp(a, b, k): return a + (b - a) * k


WARN = []
SFX = []        # (time, kind, kwargs)
LAYOUT = []     # report lines


def sfx(t, kind, **kw): SFX.append((t, kind, kw))


# ================================================================ sprite helpers
def text_sprite(text, font, fill, tracking=0.0, stroke=0, stroke_fill=None):
    asc, desc = font.getmetrics()
    pad = 6 + stroke
    if tracking:
        widths = [font.getlength(ch) for ch in text]
        tw = sum(widths) + tracking * (len(text) - 1)
    else:
        tw = font.getlength(text)
    im = Image.new('RGBA', (int(math.ceil(tw)) + 2 * pad + int(font.size * 0.25), asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if tracking:
        x = pad
        for ch, wd in zip(text, widths):
            d.text((x, pad), ch, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
            x += wd + tracking
    else:
        d.text((pad, pad), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    im.info.update(base=pad + asc, pad=pad, w=tw, spad=0)
    return im


def shadowed(im, blur=6, alpha=0.45, off=(0, 3)):
    pad = blur * 3
    out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    out.paste(sh, (pad + off[0], pad + off[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (pad, pad))
    out.info.update(im.info); out.info['spad'] = pad
    return out


def with_alpha(im, a):
    if a >= 0.999: return im
    arr = np.array(im); arr[..., 3] = (arr[..., 3].astype(np.float32) * max(0.0, a)).astype(np.uint8)
    out = Image.fromarray(arr); out.info.update(im.info)
    return out


def paste(canvas, im, x, y):
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.width or sy >= im.height or x >= canvas.width or y >= canvas.height: return
    ex, ey = x + sx, y + sy
    cw, ch = min(im.width - sx, canvas.width - ex), min(im.height - sy, canvas.height - ey)
    if cw <= 0 or ch <= 0: return
    if (sx, sy, cw, ch) != (0, 0, im.width, im.height): im = im.crop((sx, sy, sx + cw, sy + ch))
    canvas.alpha_composite(im, (ex, ey))


def put_text(canvas, spr, x, base_y, alpha=1.0):
    """Place a text sprite so its pen origin is at (x, base_y)."""
    if alpha <= 0.004: return
    s = spr.info
    paste(canvas, with_alpha(spr, alpha), x - s['pad'] - s['spad'], base_y - s['base'] - s['spad'])


def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if font.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


# ================================================================ face geometry over time
def frames_in(t0, t1):
    a = max(0, int(math.floor(t0 * FPS))); b = min(KS - 1, int(math.ceil(t1 * FPS)))
    return range(a, b + 1)


def head_top(t0, t1):
    v = [TRACK[k][1] - 0.85 * TRACK[k][2] for k in frames_in(t0, t1) if TRACK[k]]
    return min(v) if v else 420.0


def ko_bottom(t0, t1):
    v = [KO[k][3] for k in frames_in(t0, t1) if KO[k]]
    return max(v) if v else 0.0


def band(h, t0, t1, name):
    """Top y and scale for a front element of natural height h alive over [t0, t1]. Raises if no room."""
    top = max(BAND_MIN, ko_bottom(t0 - 0.1, t1 + 0.4) + 34)
    avail = BAND_MAX - top
    sc = min(1.0, avail / h) if avail > 0 else 0
    if sc < 0.7:
        raise SpecError(f'{name}: needs {h:.0f}px but only {max(0, avail):.0f}px are free between Meet\'s face '
                        f'(keep-out ends at y={top - 34:.0f}) and the captions; shorten it or move it in time')
    LAYOUT.append(f'{name}: top y={top:.0f}' + (f', scaled {sc:.2f}' if sc < 1 else ''))
    return top, sc


# ================================================================ captions: editorial column, ghost words
cap_spec = SPEC.get('captions', {})
SKIP = int(cap_spec.get('skip', 0))
fixes = {norm_word(k): v for k, v in (cap_spec.get('fixes') or {}).items()}
caps = [dict(w) for w in tl.words[SKIP:]]
for w in caps:
    w['disp'] = fixes.get(w['n'], w['text']).replace("'", '’')
    w['emph'] = False
if caps: caps[0]['disp'] = caps[0]['disp'][:1].upper() + caps[0]['disp'][1:]
for pi, e in enumerate(cap_spec.get('emphasis', [])):
    toks = [norm_word(x) for x in e.split()]
    for i in range(len(caps) - len(toks) + 1):
        if [w['n'] for w in caps[i:i + len(toks)]] == toks:
            for w in caps[i:i + len(toks)]: w['emph'] = True; w['phr'] = (pi, i)


def cfont(w): return BOLDI(EMPH_F) if w['emph'] else BOLD(CAP_F)


SPACE = 19
WEAK = {'a', 'an', 'the', 'and', 'to', 'as', 'for', 'your', 'of', 'my', 'what', 'you', 'is', 'it', 'so', 'but',
        'that', 'in', 'on', 'at', 'with', 'or', 'if', 'be', 'are', 'i', 'we', 'our', 'this', 'from',
        'before', 'after', 'about', 'into', 'than', 'by', 'their', 'his', 'her', 'very', 'more', 'can', 'even'}
BREAK_BEFORE = {'and', 'but', 'so', 'because', 'before', 'after', 'when', 'if', 'with', 'or', 'which', 'that',
                'to', 'like', 'until', 'while', 'why', 'how', 'what', 'whats', 'just', 'no'}


def gw(ws): return sum(cfont(x).getlength(x['disp']) for x in ws) + SPACE * (len(ws) - 1)
def gc(ws): return len(' '.join(x['disp'] for x in ws))


def wrap2(ws):
    """Lines for one caption group: one line if short, else the most balanced 2-line split. None if it can't fit."""
    if (gw(ws) <= CAP_MAXW * 0.86 and len(ws) <= 5) or (len(ws) <= 3 and gw(ws) <= CAP_MAXW): return [ws]
    best = None
    for i in range(1, len(ws)):
        a, b = ws[:i], ws[i:]
        wa, wb = gw(a), gw(b)
        if max(wa, wb) > CAP_MAXW: continue
        c = max(wa, wb) + (0 if b[0]['n'] in BREAK_BEFORE or a[-1]['text'][-1:] in ',.?!' else 70)
        c += 90 if a[-1]['n'] in WEAK else 0
        c += 120 if len(a) == 1 or len(b) == 1 else 0
        c += 200 if a[-1].get('phr') is not None and a[-1].get('phr') == b[0].get('phr') else 0
        c += 40 if wa < 0.6 * wb else 0
        if best is None or c < best[0]: best = (c, [a, b])
    return best[1] if best else None


def group_cost(g, nxt, phrase_len):
    if len(g) > 9 or gc(g) > 46 or wrap2(g) is None: return 1e9
    c = 3.5 + abs(gc(g) - 30) / 8
    if g[-1]['n'] in WEAK: c += 4
    if len(g) == 1 and phrase_len > 1: c += 2.5
    if g[-1]['t1'] - g[0]['t0'] > 3.4: c += 3
    if nxt is not None and nxt['n'] in BREAK_BEFORE: c -= 0.8
    if nxt is not None and g[-1].get('phr') is not None and g[-1].get('phr') == nxt.get('phr'): c += 6
    return c


def split_phrase(ph):
    n = len(ph)
    best = [0.0] + [1e18] * n; back = [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(max(0, j - 9), j):
            c = best[i] + group_cost(ph[i:j], ph[j] if j < n else None, n)
            if c < best[j]: best[j], back[j] = c, i
    out, j = [], n
    while j > 0:
        out.append(ph[back[j]:j]); j = back[j]
    return out[::-1]


def auto_groups(ws):
    phrases, cur = [], []
    for w in ws:
        if cur and (cur[-1]['text'][-1:] in '.?!;:' or w['t0'] - cur[-1]['t1'] > 0.45 or
                    (cur[-1]['text'][-1:] == ',' and gc(cur) > 14) or
                    (w['n'] in ('because', 'but', 'so') and gc(cur) > 14)):
            phrases.append(cur); cur = []
        cur.append(w)
    if cur: phrases.append(cur)
    return [g for ph in phrases for g in split_phrase(ph)]


sizes = cap_spec.get('groups')
if sizes:
    if sum(sizes) != len(caps):
        sys.exit(f'spec error: captions.groups adds up to {sum(sizes)} words but there are {len(caps)} caption words')
    groups, i = [], 0
    for n_ in sizes:
        groups.append(caps[i:i + n_]); i += n_
else:
    groups = auto_groups(caps) if caps else []


class CapGroup:
    def __init__(self, ws):
        self.ws = ws
        for w in ws: w['gdisp'] = w['disp']
        ws[-1]['gdisp'] = ws[-1]['disp'].rstrip(',;:')
        self.lines = wrap2(ws)
        if self.lines is None:
            WARN.append('caption group too wide: ' + ' '.join(w['disp'] for w in ws)); self.lines = [ws]
        n = len(self.lines)
        self.items = []
        for li, line in enumerate(self.lines):
            y = CAP_BASE - (n - 1 - li) * CAP_LH
            x = COL_X
            for w in line:
                f = cfont(w)
                sc = shadowed(text_sprite(w['gdisp'], f, CREAM), 6, 0.5, (0, 3))
                sl = shadowed(text_sprite(w['gdisp'], f, CORAL), 6, 0.5, (0, 3)) if w['emph'] else sc
                self.items.append((w, li, x, y, sc, sl))
                x += f.getlength(w['gdisp']) + SPACE
        self.t_in = ws[0]['t0'] - 0.12
        self.t_out, self.d_out = ws[-1]['t1'] + 0.3, 0.18

    def draw(self, cv, t):
        if t < self.t_in or t > self.t_out + self.d_out: return
        q = cl((t - self.t_out) / self.d_out) if t > self.t_out else 0.0
        ga = 1 - e_in3(q); lift = -14 * e_out3(q)
        for (w, li, x, y, sc, sl) in self.items:
            kl = e_expo((t - self.t_in - 0.06 * li) / 0.34)
            if kl <= 0: continue
            lit = e_out3((t - (w['t0'] - 0.05)) / 0.12)
            dy = 24 * (1 - kl) + lift + (4 * (1 - lit) if lit > 0 else 0)
            a = kl * ga
            if w['emph']:
                if lit < 1: put_text(cv, sc, x, y + dy, a * GHOST * (1 - lit))
                if lit > 0: put_text(cv, sl, x, y + dy, a * lit)
            else:
                put_text(cv, sc, x, y + dy, a * (GHOST + (1 - GHOST) * lit))


CAPS = [CapGroup(g) for g in groups]
for i, g in enumerate(CAPS):
    if i + 1 < len(CAPS):
        nxt = CAPS[i + 1]
        if nxt.ws[0]['t0'] - g.ws[-1]['t1'] < 0.6:
            g.t_out, g.d_out = nxt.ws[0]['t0'] - 0.22, 0.10
            nxt.t_in = max(nxt.t_in, g.t_out + g.d_out + 0.01)
    g.t_out = min(g.t_out, SPEECH_END - 0.12)

# the coral column rule: on while captions run, spans two lines
RULE_SPANS = []
for g in CAPS:
    a, b = g.t_in, g.t_out + g.d_out
    if RULE_SPANS and a - RULE_SPANS[-1][1] < 0.6: RULE_SPANS[-1][1] = b
    else: RULE_SPANS.append([a, b])


def draw_rule(cv, t):
    for a, b in RULE_SPANS:
        if a <= t <= b + 0.2:
            k = e_expo((t - a) / 0.45); q = e_in3(cl((t - b) / 0.2))
            y0 = CAP_BASE - CAP_LH - CAP_F * 0.78; y1 = CAP_BASE + 16
            ya = y0 + (y1 - y0) * q; yb = y0 + (y1 - y0) * k
            if yb > ya + 1: ImageDraw.Draw(cv).rectangle((COL_X - 30, ya, COL_X - 27, yb), fill=CORAL + (255,))


# ================================================================ page (lower band)
page_mode = SPEC.get('page', 'auto')
if page_mode == 'auto': page_mode = 'solid' if plan.get('burned_in') else 'soft'
PAGE = None
if page_mode != 'none':
    if page_mode == 'solid':
        lower = plan['burned_in']['lower'] if plan.get('burned_in') else 0.58
        pb = int(lower * H) - 16; pa = pb - 170; amax = 1.0
    else:
        pa, pb, amax = 1080, 1440, 0.84
    ys = np.arange(H, dtype=np.float32)
    kk = np.clip((ys - pa) / (pb - pa), 0, 1); kk = kk * kk * (3 - 2 * kk) * amax
    shade = np.clip((ys - pb) / (H - pb), 0, 1)
    rgb = np.array(INK, np.float32)[None, None, :] * (1 - 0.25 * shade[:, None, None])
    rgb = np.broadcast_to(rgb, (H, W, 3)).copy()
    rng_p = np.random.default_rng(3)
    rgb += cv2.resize(rng_p.standard_normal((H // 2, W // 2)).astype(np.float32) * 2.2, (W, H))[..., None]
    alpha = np.broadcast_to(kk[:, None], (H, W))
    PAGE = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), alpha * 255]).astype(np.uint8), 'RGBA')

# ================================================================ brand
BRAND_TXT = (SPEC.get('brand') or {}).get('text', 'Dr Meet Desai')
BRAND = shadowed(text_sprite(BRAND_TXT.upper(), BOLD(23), CREAM + (225,), tracking=5), 5, 0.6, (0, 2))


# ================================================================ elements
class El:
    depth = False
    d_out = 0.3
    name = ''

    def alive(self, t): return self.t_in - 0.05 <= t <= self.t_out + self.d_out + 0.05

    def exit_k(self, t): return e_in3(cl((t - self.t_out) / self.d_out)) if t > self.t_out else 0.0


ROMAN = ['i.', 'ii.', 'iii.', 'iv.', 'v.', 'vi.', 'vii.', 'viii.']


class Masthead(El):
    """Giant serif word standing BEHIND Meet, above his head like a magazine masthead."""
    depth = True

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in'), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        self.d_out = 0.32
        caps_style = s.get('style', 'caps') == 'caps'
        txt = s['text'].upper() if caps_style else s['text']
        color = CORAL if s.get('color') == 'coral' else CREAM
        fnt = BOLD if caps_style else BOLDI
        top_head = head_top(self.t_in, self.t_out)
        # caps: his hair overlaps the bottom 30% of the letters; italics sit higher so descenders (y, g) stay clear
        occ_t = 0.30 if caps_style else -0.10
        size = 430
        while True:
            f = fnt(size); tr = size * 0.035 if caps_style else 0
            wd = sum(f.getlength(ch) for ch in txt) + tr * (len(txt) - 1)
            asc = f.getmetrics()[0]
            ink = asc - f.getbbox(txt)[1]                 # ink height above the baseline
            yb = top_head + occ_t * ink
            if wd <= 960 and yb - ink >= TOP_SAFE: break
            if wd <= 960 and size <= 130: break
            size -= 6
        if yb - ink < TOP_SAFE: yb = TOP_SAFE + ink
        occ = (yb - top_head) / ink
        if occ > 0.55:
            WARN.append(f'{nm}: Meet\'s head covers {occ:.0%} of the title height - little headroom in this shot; '
                        'use a shorter word or move it to a wider shot')
        LAYOUT.append(f'{nm}: "{txt}" {size}px, ink {ink:.0f}px, baseline y={yb:.0f}, head top y={top_head:.0f}'
                      f' (head overlaps {max(0, occ):.0%})')
        self.letters = []
        x = W / 2 - wd / 2
        for ch in txt:
            spr = shadowed(text_sprite(ch, f, color), 16, 0.38, (0, 10))
            self.letters.append((spr, x))
            x += f.getlength(ch) + tr
        self.yb, self.ink = yb, ink
        sfx(self.t_in + 0.04, 'boom')

    def draw(self, cv, t):
        n = len(self.letters)
        p = t - self.t_in
        for i, (spr, x) in enumerate(self.letters):
            ti = 0.045 * i
            k = e_expo((p - ti) / 0.6)
            a = cl((p - ti) / 0.2)
            q = e_in3(cl((t - self.t_out - 0.03 * (n - 1 - i)) / 0.3)) if t > self.t_out else 0
            a *= 1 - q
            if a <= 0.004: continue
            dy = (1 - k) * 0.5 * self.ink - 0.22 * self.ink * q
            xx = W / 2 + (x - W / 2) * (1 + 0.07 * (1 - k))
            put_text(cv, spr, xx, self.yb + dy, a)


class DepthImage(El):
    """A picture standing behind Meet, beside his head."""
    depth = True

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in'), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        im = Image.open(s['path']).convert('RGBA')
        sc = min(s.get('width', 330) / im.width, 420 / im.height)
        self.im = shadowed(im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS), 18, 0.4, (0, 12))
        ks = [k for k in frames_in(self.t_in, self.t_out) if TRACK[k]]
        cy = np.mean([TRACK[k][1] for k in ks]) if ks else 600
        side = s.get('side', 'right')
        self.cx = W * (0.80 if side == 'right' else 0.20); self.cy = max(TOP_SAFE + self.im.height / 2, cy - 40)
        sfx(self.t_in, 'swell')

    def draw(self, cv, t):
        k = e_expo((t - self.t_in) / 0.5); q = self.exit_k(t)
        a = cl((t - self.t_in) / 0.2) * (1 - q)
        if a <= 0: return
        paste(cv, with_alpha(self.im, a), self.cx - self.im.width / 2, self.cy - self.im.height / 2 + 60 * (1 - k) - 30 * q)


def typed(text, k_chars):
    return text[:max(0, min(len(text), int(k_chars)))]


class Index(El):
    """Numbered index that types itself out, item by item, as Meet names each one. No panel, no card."""

    def __init__(self, s, nm):
        self.name = nm
        items = s['items']
        if not items: raise SpecError(f'{nm}: no items')
        self.title = s.get('title')
        self.ti = [tl.T(it['in'], 'in') for it in items]
        self.t_in = tl.T(s['in'], 'in') if s.get('in') is not None else self.ti[0] - (0.3 if self.title else 0)
        self.t_out = tl.T(s.get('out', 'end'), 'out')
        n = len(items)
        cols = int(s.get('cols', 2 if n >= 4 else 1))
        rows = math.ceil(n / cols)
        TH, ROW = (60 if self.title else 0), 76
        top, sc = band(TH + rows * ROW, self.t_in, self.t_out, nm)
        self.sc = sc
        self.f_title = BOLD(26 * sc); self.f_num = ITAL(44 * sc); self.f_txt = BOLD(52 * sc)
        colw = (RIGHT_X - COL_X) / cols
        self.items = []
        for i, it in enumerate(items):
            r, c = (i // cols, i % cols) if cols > 1 else (i, 0)
            x = COL_X + c * colw; yb = top + TH * sc + (r + 0.72) * ROW * sc
            txt = it['text'].replace("'", '’')
            if (x - COL_X) + 74 * sc + self.f_txt.getlength(txt) > (c + 1) * colw + 10:
                WARN.append(f'{nm}: item "{txt}" is wider than its column')
            self.items.append(dict(txt=txt, num=ROMAN[i % len(ROMAN)], x=x, yb=yb, t=self.ti[i], colw=colw))
            sfx(self.ti[i], 'keys', n=len(txt), rate=30)
        self.title_y = top + 30 * sc
        if self.title:
            self.title_txt = self.title.upper()
            sfx(self.t_in, 'keys', n=len(self.title_txt), rate=45, vol=0.6)
        self.cache = {}

    def spr(self, key, txt, font, fill, tracking=0):
        k = (key, txt)
        if k not in self.cache: self.cache[k] = shadowed(text_sprite(txt, font, fill, tracking), 5, 0.5, (0, 3))
        return self.cache[k]

    def draw(self, cv, t):
        q = self.exit_k(t)
        d = ImageDraw.Draw(cv)
        sc = self.sc
        if self.title:
            kq = cl(q * 1.3)
            s = typed(self.title_txt, (t - self.t_in) * 45)
            if s:
                put_text(cv, self.spr('t', s, self.f_title, CORAL, 5 * sc), COL_X - 24 * kq, self.title_y, 1 - kq)
                full_w = self.f_title.getlength(self.title_txt) + 5 * sc * len(self.title_txt)
                kr = e_out3((t - self.t_in - 0.15) / 0.6) * (1 - kq)
                x0 = COL_X + full_w + 18; x1 = lerp(x0, RIGHT_X, kr)
                if x1 > x0 + 2:
                    d.rectangle((x0, self.title_y - 8 * sc, x1, self.title_y - 7 * sc + 1), fill=CREAM + (int(90 * (1 - kq)),))
        for i, it in enumerate(self.items):
            p = t - it['t']
            if p < 0: continue
            kq = cl(q * 1.3 - 0.05 * i)
            a = 1 - e_in3(kq); dx = -26 * e_in3(kq)
            if a <= 0: continue
            # numeral first, then the words type out behind a coral caret
            put_text(cv, self.spr('n', it['num'], self.f_num, CORAL), it['x'] + dx, it['yb'], a * cl(p / 0.08))
            tx = it['x'] + 74 * sc + dx
            s = typed(it['txt'], p * 30)
            if s: put_text(cv, self.spr('x', s, self.f_txt, CREAM), tx, it['yb'], a)
            done = p * 30 >= len(it['txt'])
            caret_on = (not done) or (p - len(it['txt']) / 30 < 0.5 and int(p * 4) % 2 == 0)
            if caret_on:
                cx = tx + self.f_txt.getlength(s) + 5
                d.rectangle((cx, it['yb'] - 40 * sc, cx + 3, it['yb'] + 7 * sc), fill=CORAL + (int(255 * a),))
            kr = e_out3((p - 0.1) / 0.5) * a
            if kr > 0:
                d.rectangle((it['x'] + dx, it['yb'] + 20 * sc, it['x'] + dx + (it['colw'] - 34) * kr, it['yb'] + 20 * sc + 1),
                            fill=CREAM + (int(60 * a),))


class Ticker(El):
    """Big outlined serif words on a conveyor: each new item slides in at the right, filled coral, as it is said."""

    def __init__(self, s, nm):
        self.name = nm
        items = s['items']
        self.ti = [tl.T(it['in'], 'in') for it in items]
        self.t_in = tl.T(s['in'], 'in') if s.get('in') is not None else self.ti[0] - 0.05
        self.t_out = tl.T(s.get('out', 'end'), 'out'); self.d_out = 0.35
        top, sc = band(130, self.t_in, self.t_out, nm)
        f = BOLD(104 * sc)
        self.yb = top + 100 * sc; self.sc = sc
        self.spr_o, self.spr_f, self.wd = [], [], []
        for it in items:
            txt = it['text'].replace("'", '’')
            self.spr_o.append(text_sprite(txt, f, (0, 0, 0, 0), stroke=2, stroke_fill=CREAM + (235,)))
            self.spr_f.append(shadowed(text_sprite(txt, f, CORAL), 8, 0.45, (0, 4)))
            self.wd.append(f.getlength(txt))
            sfx(tl.T(it['in'], 'in'), 'slide')
        self.gap = 90 * sc
        self.X = [0.0]
        for w_ in self.wd[:-1]: self.X.append(self.X[-1] + w_ + self.gap)

    def offset(self, t):
        tgt = [RIGHT_X - (self.X[i] + self.wd[i]) for i in range(len(self.wd))]
        off = W + 40
        for i, ti in enumerate(self.ti):
            if t < ti - 0.05: break
            off = lerp(off, tgt[i], e_expo((t - ti + 0.05) / 0.55))
        return off - 16 * max(0, t - self.ti[0])

    def draw(self, cv, t):
        q = self.exit_k(t)
        off = self.offset(min(t, self.t_out)) - 400 * q
        a_all = 1 - q
        d = ImageDraw.Draw(cv)
        cur = max([i for i, ti in enumerate(self.ti) if t >= ti - 0.05], default=-1)
        for i in range(len(self.wd)):
            x = off + self.X[i]
            if x > W or x + self.wd[i] < 0: continue
            if i == cur:
                put_text(cv, self.spr_f[i], x, self.yb, a_all * e_out3((t - self.ti[i]) / 0.2))
            elif i < cur:
                ko = e_out3((t - self.ti[i + 1]) / 0.3)
                put_text(cv, self.spr_f[i], x, self.yb, a_all * (1 - ko))
                put_text(cv, self.spr_o[i], x, self.yb, a_all * ko * 0.9)
            else:
                continue
            if i < cur:
                dx_ = x + self.wd[i] + self.gap / 2
                r = 7 * self.sc
                d.ellipse((dx_ - r, self.yb - 34 * self.sc - r, dx_ + r, self.yb - 34 * self.sc + r), fill=CORAL + (int(255 * a_all),))


class Strike(El):
    """A phrase in italic that gets scribbled out with a coral pen stroke."""

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in'), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        self.t_at = tl.T(s.get('at', s.get('in')), 'at') + 0.05
        lines0 = wrap(s['text'], ITAL(66), RIGHT_X - COL_X)
        top, sc = band(30 + 84 * len(lines0), self.t_in, self.t_out, nm)
        f = ITAL(66 * sc)
        self.lines = []
        for j, ln in enumerate(wrap(s['text'], f, RIGHT_X - COL_X)):
            yb = top + (66 + 84 * j) * sc
            self.lines.append((shadowed(text_sprite(ln, f, CREAM), 6, 0.5, (0, 3)), yb, f.getlength(ln)))
        self.sc = sc
        sfx(self.t_at, 'scratch')

    def draw(self, cv, t):
        q = self.exit_k(t)
        a = 1 - q
        dim = 1 - 0.45 * e_out3((t - self.t_at - 0.25) / 0.4)
        for j, (spr, yb, wd) in enumerate(self.lines):
            k = e_expo((t - self.t_in - 0.08 * j) / 0.4)
            if k <= 0: continue
            put_text(cv, spr, COL_X, yb + 20 * (1 - k) + 10 * q, a * k * dim)
            ks = e_io((t - self.t_at - 0.14 * j) / 0.32)
            if ks > 0:
                pts = []
                n = 36
                for i in range(n + 1):
                    u = i / n * ks
                    pts.append((COL_X - 12 + (wd + 24) * u, yb - 20 * self.sc + 3 * math.sin(u * 9.0) - 6 * u + 10 * q))
                ImageDraw.Draw(cv).line(pts, fill=CORAL + (int(255 * a),), width=max(3, int(7 * self.sc)), joint='curve')


class Quote(El):
    """Pull quote: a hanging coral quotation mark and italic lines that wipe on."""

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in'), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        self.d_out = 0.25
        lines0 = wrap(s['text'], BOLDI(56), RIGHT_X - COL_X - 70)
        top, sc = band(max(150, 30 + 72 * len(lines0)), self.t_in, self.t_out, nm)
        f = BOLDI(56 * sc)
        self.lines = [(shadowed(text_sprite(ln, f, CREAM), 6, 0.5, (0, 3)), top + (62 + 72 * j) * sc)
                      for j, ln in enumerate(wrap(s['text'], f, RIGHT_X - COL_X - 70 * sc))]
        self.glyph = shadowed(text_sprite('“', BOLD(190 * sc), CORAL), 6, 0.4, (0, 3))
        self.gy = top + 150 * sc
        self.tx = COL_X + 70 * sc
        sfx(self.t_in, 'swell')

    def draw(self, cv, t):
        q = self.exit_k(t); a = 1 - q
        k = e_expo((t - self.t_in) / 0.45)
        if k > 0: put_text(cv, self.glyph, COL_X - 26, self.gy - 30 * (1 - k), a * cl(k * 1.5))
        for j, (spr, yb) in enumerate(self.lines):
            kw = e_out3((t - self.t_in - 0.15 - 0.16 * j) / 0.55)
            if kw <= 0: continue
            cw = max(1, int(spr.width * kw))
            part = spr.crop((0, 0, cw, spr.height)); part.info.update(spr.info)
            put_text(cv, part, self.tx, yb - 8 * q, a)


class Stat(El):
    """A big counting number with an italic label beside it."""

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in'), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        top, sc = band(170, self.t_in, self.t_out, nm)
        self.v = float(s['value']); self.dec = int(s.get('decimals', 0))
        self.pre, self.suf = s.get('prefix', ''), s.get('suffix', '')
        self.f = BOLD(150 * sc); self.yb = top + 140 * sc
        full = f'{self.pre}{self.v:,.{self.dec}f}{self.suf}'
        lx = COL_X + self.f.getlength(full) + 34 * sc
        fl = ITAL(40 * sc)
        lines = wrap(s.get('label', ''), fl, RIGHT_X - lx)
        if len(lines) > 3: WARN.append(f'{nm}: label too long for the space beside the number')
        self.label = [(shadowed(text_sprite(ln, fl, CREAM), 5, 0.5, (0, 3)), lx, top + (62 + 50 * j) * sc)
                      for j, ln in enumerate(lines[:3])]
        self.cache = {}
        for i in range(8): sfx(self.t_in + 0.08 * i, 'tick')

    def draw(self, cv, t):
        if t < self.t_in: return
        q = self.exit_k(t); a = 1 - q
        k = e_out3((t - self.t_in) / 0.85)
        s = f'{self.pre}{self.v * k:,.{self.dec}f}{self.suf}'
        if s not in self.cache: self.cache[s] = shadowed(text_sprite(s, self.f, CORAL), 8, 0.45, (0, 4))
        put_text(cv, self.cache[s], COL_X, self.yb + 14 * q, a * cl((t - self.t_in) / 0.15))
        for j, (spr, x, yb) in enumerate(self.label):
            kk = e_expo((t - self.t_in - 0.3 - 0.1 * j) / 0.4)
            put_text(cv, spr, x + 20 * (1 - kk), yb, a * kk)


class Label(El):
    """Small spaced-caps kicker with a hairline, e.g. the series name and episode number."""

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in', 0.0), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        top, sc = band(60, self.t_in, self.t_out, nm)
        self.txt = s['text'].upper(); self.f = BOLD(28 * sc); self.sc = sc
        self.yb = top + 40 * sc
        self.cache = {}
        sfx(self.t_in, 'keys', n=len(self.txt), rate=40, vol=0.6)

    def draw(self, cv, t):
        q = self.exit_k(t); a = 1 - q
        s = typed(self.txt, (t - self.t_in) * 40)
        if not s: return
        if s not in self.cache: self.cache[s] = shadowed(text_sprite(s, self.f, CORAL, 6 * self.sc), 5, 0.5, (0, 2))
        put_text(cv, self.cache[s], COL_X - 20 * q, self.yb, a)
        full = self.f.getlength(self.txt) + 6 * self.sc * len(self.txt)
        kr = e_out3((t - self.t_in - 0.2) / 0.7) * a
        x0 = COL_X + full + 18
        if kr > 0:
            ImageDraw.Draw(cv).rectangle((x0, self.yb - 9 * self.sc, lerp(x0, RIGHT_X, kr), self.yb - 8 * self.sc),
                                         fill=CREAM + (int(90 * a),))


class Photo(El):
    """A user picture as a small tilted print with a cream border (the same print as the ending)."""

    def __init__(self, s, nm):
        self.name = nm
        self.t_in = tl.T(s.get('in'), 'in'); self.t_out = tl.T(s.get('out', 'end'), 'out')
        im = Image.open(s['path']).convert('RGBA')
        top, sc = band(250, self.t_in, self.t_out, nm)
        hh = 230 * sc; r = hh / im.height
        im = im.resize((max(1, int(im.width * r)), max(1, int(hh))), Image.LANCZOS)
        if s.get('border', True):
            b = int(10 * sc); fr = Image.new('RGBA', (im.width + 2 * b, im.height + 2 * b), CREAM + (255,))
            fr.alpha_composite(im, (b, b)); im = fr
        self.im = shadowed(im.rotate(float(s.get('rotate', -3)), resample=Image.BICUBIC, expand=True), 14, 0.5, (0, 8))
        align = s.get('align', 'right')
        self.cx = {'left': COL_X + self.im.width / 2 - 20, 'center': W / 2}.get(align, RIGHT_X - self.im.width / 2 + 20)
        self.cy = top + 125 * sc
        sfx(self.t_in, 'slide')

    def draw(self, cv, t):
        k = e_expo((t - self.t_in) / 0.5); q = self.exit_k(t)
        a = cl((t - self.t_in) / 0.15) * (1 - q)
        if a <= 0: return
        paste(cv, with_alpha(self.im, a), self.cx - self.im.width / 2, self.cy - self.im.height / 2 + 70 * (1 - k) + 30 * q)


BUILDERS = dict(masthead=Masthead, depth_image=DepthImage, index=Index, list=Index, ticker=Ticker, strike=Strike,
                quote=Quote, stat=Stat, label=Label, image=Photo)

ELEMENTS = []
try:
    for i, s in enumerate(SPEC.get('elements', [])):
        typ = s.get('type')
        if typ not in BUILDERS:
            raise SpecError(f'element {i}: unknown type {typ!r} (types: {", ".join(sorted(BUILDERS))})')
        ELEMENTS.append(BUILDERS[typ](s, f'{i}:{typ}'))
except SpecError as e:
    sys.exit(f'spec error: {e}')

DEPTH_EL = [e for e in ELEMENTS if e.depth]
FRONT_EL = [e for e in ELEMENTS if not e.depth]
for ia, a_ in enumerate(FRONT_EL):
    for b_ in FRONT_EL[ia + 1:]:
        if min(a_.t_out, b_.t_out) - max(a_.t_in, b_.t_in) > 0.05:
            WARN.append(f'{a_.name} and {b_.name} are on screen together ({max(a_.t_in, b_.t_in):.2f}-'
                        f'{min(a_.t_out, b_.t_out):.2f}s) and share the band below the face; end one earlier')
for e in DEPTH_EL:
    for k in frames_in(e.t_in, e.t_out + e.d_out):
        if TRACK[k] and abs(TRACK[k][4]) > 0.5:
            WARN.append(f'{e.name} overlaps a whip transition at {k / FPS:.2f}s; end it before the shot change')
            break


def brand_alpha(t):
    a = cl((t - 0.25) / 0.4)
    for e in DEPTH_EL:
        if isinstance(e, Masthead):
            a *= 1 - cl((t - e.t_in + 0.25) / 0.2) * (1 - cl((t - e.t_out - e.d_out) / 0.3))
    return a


# ================================================================ face guard
def ko_mask_apply(arr, k, feather=28):
    """Zero the FRONT layer's alpha inside the keep-out rectangle (feathered just outside it)."""
    b = KO[k]
    if b is None: return
    x0, y0, x1, y1 = b
    X0, Y0 = int(max(0, x0 - feather)), int(max(0, y0 - feather))
    X1, Y1 = int(min(W, x1 + feather + 1)), int(min(H, y1 + feather + 1))
    if X1 <= X0 or Y1 <= Y0: return
    xs = np.arange(X0, X1, dtype=np.float32); ys = np.arange(Y0, Y1, dtype=np.float32)
    dx = np.maximum(np.maximum(x0 - xs, 0), xs - x1)[None, :]
    dy = np.maximum(np.maximum(y0 - ys, 0), ys - y1)[:, None]
    m = np.clip(np.sqrt(dx * dx + dy * dy) / feather, 0, 1)        # 0 inside the box -> 1 outside the feather
    arr[Y0:Y1, X0:X1, 3] = (arr[Y0:Y1, X0:X1, 3].astype(np.float32) * m).astype(np.uint8)


def face_core(k):
    """Ellipse over the face (contains the whole detection box) that occludes depth titles even where the
    person matte misses. Returns (mask, x0, y0)."""
    cx, cy, w = TRACK[k][:3]
    rx, ry = 0.68 * w, 0.80 * w
    X0, X1 = int(max(0, cx - 1.15 * rx)), int(min(W, cx + 1.15 * rx + 1))
    Y0, Y1 = int(max(0, cy - 1.15 * ry)), int(min(H, cy + 1.15 * ry + 1))
    xs = (np.arange(X0, X1, dtype=np.float32) - cx) / rx
    ys = (np.arange(Y0, Y1, dtype=np.float32) - cy) / ry
    rho = np.sqrt(xs[None, :] ** 2 + ys[:, None] ** 2)
    return np.clip((1.12 - rho) / 0.12, 0, 1), X0, Y0


def face_box(k):
    cx, cy, w = TRACK[k][:3]
    return (int(max(0, cx - 0.5 * w)), int(max(0, cy - 0.5 * w)), int(min(W, cx + 0.5 * w + 1)), int(min(H, cy + 0.5 * w + 1)))


GUARD = dict(checked=0, front_hits=0, depth_hits=0, fallback=0, worst=0.0)
SEG = None
GRAIN = [cv2.resize(np.random.default_rng(50 + i).standard_normal((H // 2, W // 2)).astype(np.float32) * 5.0,
                    (W, H))[..., None] for i in range(6)]
CLIP_STARTS = {c['out0'] for c in plan['clips']}


def compose(k, base_rgb, seq=False):
    """Composite one output frame (numpy HxWx3 uint8 in, out). seq=True during the full sequential render."""
    global SEG
    t = k / FPS
    out = base_rgb
    tr = TRACK[k]
    # ---- depth titles (behind Meet)
    live_depth = [e for e in DEPTH_EL if e.alive(t)]
    if live_depth and tr is not None:
        dc = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        for e in live_depth: e.draw(dc, t)
        bb = dc.getbbox()
        if bb:
            if SEG is None:
                from seg import Segmenter
                SEG = Segmenter(WORK)
            matte = SEG.mask(k, base_rgb, reset=(not seq) or k in CLIP_STARTS)
            m, fx0, fy0 = face_core(k)
            occ = matte.copy()
            sub = occ[fy0:fy0 + m.shape[0], fx0:fx0 + m.shape[1]]
            occ[fy0:fy0 + m.shape[0], fx0:fx0 + m.shape[1]] = np.maximum(sub, m[:sub.shape[0], :sub.shape[1]])
            x0, y0, x1, y1 = bb
            d = np.asarray(dc, np.float32)[y0:y1, x0:x1] / 255.0
            A = d[..., 3:4] * (1 - occ[y0:y1, x0:x1, None])
            fb = face_box(k)
            ix0, iy0, ix1, iy1 = max(fb[0], x0), max(fb[1], y0), min(fb[2], x1), min(fb[3], y1)
            if ix1 > ix0 and iy1 > iy0:
                v = float(A[iy0 - y0:iy1 - y0, ix0 - x0:ix1 - x0].max())
                if v > 0.02: GUARD['depth_hits'] += 1; GUARD['worst'] = max(GUARD['worst'], v)
            reg = out[y0:y1, x0:x1].astype(np.float32)
            reg = reg * (1 - A) + (d[..., :3] * 255 + GRAIN[k % 6][y0:y1, x0:x1]) * A
            out = out.copy(); out[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(np.uint8)
    # ---- page + front graphics
    fc = PAGE.copy() if PAGE is not None else Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ba = brand_alpha(t)
    if ba > 0: put_text(fc, BRAND, 64, 150, ba)
    draw_rule(fc, t)
    for g in CAPS: g.draw(fc, t)
    for e in FRONT_EL:
        if e.alive(t): e.draw(fc, t)
    arr = np.array(fc)
    if tr is not None:
        ko_mask_apply(arr, k)
        fb = face_box(k)
        v = int(arr[fb[1]:fb[3], fb[0]:fb[2], 3].max()) if fb[3] > fb[1] and fb[2] > fb[0] else 0
        GUARD['checked'] += 1
        if not tr[3]: GUARD['fallback'] += 1
        if v > 5: GUARD['front_hits'] += 1; GUARD['worst'] = max(GUARD['worst'], v / 255)
    A = arr[..., 3:4].astype(np.float32) / 255.0
    nz = np.nonzero(arr[..., 3].max(axis=1) > 0)[0]
    if len(nz):
        y0, y1 = nz[0], nz[-1] + 1
        reg = out[y0:y1].astype(np.float32) * (1 - A[y0:y1]) + arr[y0:y1, :, :3].astype(np.float32) * A[y0:y1]
        if out is base_rgb: out = out.copy()
        out[y0:y1] = np.clip(reg, 0, 255).astype(np.uint8)
    return out


# ================================================================ ending: snapshot -> photo print -> end card
FROZEN = None


def ending(k, card_rgb):
    if FROZEN is None: return card_rgb
    u = (k - KS) / FPS
    if u > 1.12: return card_rgb
    kA = e_expo(u / 0.42)
    kC = e_in3((u - 0.60) / 0.48) if u > 0.60 else 0.0
    scale = 1 - 0.37 * kA
    rot = -3.5 * kA - 11 * kC
    bw = int(26 * kA)
    ph = Image.fromarray(FROZEN).resize((max(2, int(W * scale)), max(2, int(H * scale))), Image.LANCZOS)
    if bw > 0:
        fr = Image.new('RGB', (ph.width + 2 * bw, ph.height + 2 * bw + int(bw * 2.2)), CREAM)
        fr.paste(ph, (bw, bw)); ph = fr
    ph = ph.convert('RGBA').rotate(rot, resample=Image.BICUBIC, expand=True)
    cx = W / 2 - W * 0.42 * kC; cy = H / 2 - 30 * kA + H * 0.95 * kC
    bg = Image.fromarray(card_rgb).convert('RGBA')
    sh = Image.new('RGBA', ph.size, (0, 0, 0, 0)); sh.putalpha(ph.split()[3].point(lambda v: int(v * 0.55 * kA)))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    paste(bg, sh, cx - ph.width / 2 + 6, cy - ph.height / 2 + 26)
    paste(bg, ph, cx - ph.width / 2, cy - ph.height / 2)
    return np.asarray(bg.convert('RGB'))


if HAS_CARD:
    sfx(SPEECH_END - 0.03, 'shutter')
    sfx(SPEECH_END + 0.58, 'whoosh')
for c in plan['clips']:
    if c.get('scene_entry') and not c.get('endcard'):
        sfx(c['out0'] / FPS - 0.16, 'whoosh', vol=0.8)


# ================================================================ SRT + report
def ts(t):
    ms = int(round(max(0, t) * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(path):
    cues = []
    if SKIP:
        sk = tl.words[:SKIP]
        cues.append([sk[0]['t0'], CAPS[0].t_in if CAPS else sk[-1]['t1'] + 0.5, ' '.join(w['text'] for w in sk)])
    for g in CAPS:
        cues.append([g.t_in + 0.01, g.t_out + g.d_out, ' '.join(w['disp'] for w in g.ws)])
    open(path, 'w').write('\n'.join(f'{i + 1}\n{ts(a)} --> {ts(b)}\n{x}\n' for i, (a, b, x) in enumerate(cues)))


srt_path = ARGS.srt or re.sub(r'\.mp4$', '', ARGS.out) + '-captions.srt'


def report():
    print('caption groups (| = new group, / = line break):')
    print('  ' + ' | '.join(' / '.join(' '.join(w['disp'] for w in ln) for ln in g.lines) for g in CAPS))
    print('elements (in -> out, seconds):')
    for e in sorted(ELEMENTS, key=lambda e: e.t_in):
        print(f'  {e.t_in:6.2f} -> {min(e.t_out, SPEECH_END):6.2f}  {e.name}' + ('  [behind Meet]' if e.depth else ''))
    print('layout:')
    for l_ in LAYOUT: print('  ' + l_)
    fb = sum(1 for k in range(KS) if TRACK[k] and not TRACK[k][3])
    kb = [b[3] for b in KO[:KS] if b]
    print(f'face track: {KS} frames, {fb} on widened fallback boxes; face keep-out zone ends between y={min(kb):.0f} '
          f'and y={max(kb):.0f}')
    print(f'page: {page_mode}; speech ends {SPEECH_END:.2f}s, total {TOTAL / FPS:.2f}s, end card: '
          + (plan['endcard']['name'] if HAS_CARD else 'none'))
    for w_ in WARN: print('WARNING:', w_)


# ================================================================ SFX: boom, typewriter keys, pen scratch, whoosh, shutter
SR = 48000
rng = np.random.default_rng(11)


def noise_sweep(dur, a0, a1):
    n = int(dur * SR); x = rng.standard_normal(n)
    a = np.linspace(a0, a1, n) ** 1.5
    y = np.zeros(n); acc = 0.0
    for i in range(n): acc += a[i] * (x[i] - acc); y[i] = acc
    y = y - 0.5 * np.convolve(y, np.ones(30) / 30, mode='same')
    return y / (np.abs(y).max() + 1e-9), n


def s_boom(**kw):
    n = int(1.1 * SR); t = np.arange(n) / SR
    f = 42 + 40 * np.exp(-t / 0.10); ph = 2 * np.pi * np.cumsum(f) / SR
    body = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * np.exp(-t / 0.35) * np.minimum(1, t / 0.004)
    air = rng.standard_normal(n) * np.exp(-t / 0.03) * 0.25
    return 0.22 * (body + air)


def s_keys(n=8, rate=30, vol=1.0, **kw):
    n = max(1, int(n)); dur = n / rate + 0.06; N = int(dur * SR); y = np.zeros(N)
    L = int(0.02 * SR); tt = np.arange(L) / SR
    for i in range(n):
        st = max(0, int((i / rate + rng.uniform(-0.005, 0.005)) * SR))
        click = (rng.standard_normal(L) * 0.6 + np.sin(2 * np.pi * rng.uniform(1900, 2700) * tt) * 0.5) * np.exp(-tt / 0.003)
        thock = np.sin(2 * np.pi * rng.uniform(150, 210) * tt) * np.exp(-tt / 0.007) * 0.5
        e = min(N, st + L); y[st:e] += ((click + thock) * rng.uniform(0.55, 1.0))[:e - st]
    return 0.03 * vol * y


def s_scratch(**kw):
    n = int(0.34 * SR); t = np.arange(n) / SR; x = rng.standard_normal(n)
    y = np.diff(x, prepend=0) * 0.5 + x * 0.15
    env = np.sin(np.pi * t / 0.34) ** 0.6 * (0.55 + 0.45 * np.sin(2 * np.pi * 19 * t))
    return 0.05 * y * env


def s_whoosh(vol=1.0, **kw):
    y, n = noise_sweep(0.38, 0.03, 0.55)
    return 0.07 * vol * y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2


def s_slide(**kw):
    y, n = noise_sweep(0.26, 0.02, 0.3)
    return 0.04 * y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2


def s_swell(**kw):
    y, n = noise_sweep(0.5, 0.01, 0.35)
    u = np.linspace(0, 1, n)
    return 0.045 * y * u ** 2 * np.minimum(1, (1 - u) * 12)


def s_shutter(**kw):
    n = int(0.25 * SR); y = np.zeros(n)
    for st, a in ((0, 1.0), (int(0.075 * SR), 0.8)):
        L = int(0.05 * SR); t = np.arange(L) / SR
        c = (rng.standard_normal(L) * np.exp(-t / 0.004) + np.sin(2 * np.pi * 1150 * t) * np.exp(-t / 0.012) * 0.6
             + np.sin(2 * np.pi * 3400 * t) * np.exp(-t / 0.003) * 0.4) * a
        y[st:st + L] += c
    return 0.11 * y


def s_tick(**kw):
    n = int(0.03 * SR); t = np.arange(n) / SR
    return 0.03 * np.sin(2 * np.pi * 1700 * t) * np.exp(-t / 0.008)


KIND = dict(boom=s_boom, keys=s_keys, scratch=s_scratch, whoosh=s_whoosh, slide=s_slide, swell=s_swell,
            shutter=s_shutter, tick=s_tick)


def build_audio():
    voice = np.load(f'{WORK}/voice.npy')
    fx = np.zeros(len(voice), np.float32)
    for t, kind, kw in SFX:
        s = KIND[kind](**kw).astype(np.float32); i = int(t * SR)
        if i < 0: s = s[-i:]; i = 0
        if i >= len(fx) or not len(s): continue
        e = min(len(fx), i + len(s)); fx[i:e] += s[:e - i]
    pcm = (np.clip(voice + fx[:, None], -1, 1) * 32767).astype(np.int16)
    with wave.open(f'{WORK}/mix.wav', 'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())


# ================================================================ main
report()
write_srt(srt_path)
print('srt ->', srt_path)
if ARGS.dry:
    sys.exit(0)


def read_frame(k):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{k / FPS:.4f}', '-i', f'{WORK}/base.mp4', '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw[:W * H * 3], np.uint8).reshape(H, W, 3) if len(raw) >= W * H * 3 else None


if ARGS.preview:
    times = [float(x) for x in ARGS.preview.split(',') if x.strip()]
    tiles = []
    for t in times:
        k = min(TOTAL - 1, int(round(t * FPS)))
        if k >= KS and HAS_CARD:
            FROZEN = compose(KS - 1, read_frame(KS - 1))
            im = ending(k, read_frame(k))
        else:
            im = compose(k, read_frame(k))
        im = Image.fromarray(im); im.save(f'{WORK}/prev_{t:06.2f}.jpg', quality=88)
        th = im.resize((270, 480), Image.LANCZOS)
        ImageDraw.Draw(th).text((8, 8), f'{t:.2f}s', fill=(255, 255, 0), font=BOLD(24), stroke_width=3, stroke_fill=(0, 0, 0))
        tiles.append(th)
    if tiles:
        cols = min(6, len(tiles)); rows = math.ceil(len(tiles) / cols)
        sheet = Image.new('RGB', (cols * 270, rows * 480), (0, 0, 0))
        for i, th in enumerate(tiles): sheet.paste(th, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(f'{WORK}/previews.jpg', quality=85)
        print('previews ->', f'{WORK}/previews.jpg')
    print(f"face guard on previews: {GUARD['front_hits'] + GUARD['depth_hits']} frame(s) with graphics in the face box")
    sys.exit(0)

build_audio()
meas = subprocess.run(['ffmpeg', '-hide_banner', '-i', f'{WORK}/mix.wav', '-af',
                       'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                      capture_output=True, text=True).stderr
m = json.loads(meas[meas.rindex('{'):meas.rindex('}') + 1])
LN = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
      f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f'{WORK}/base.mp4', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen([
    'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-i', f'{WORK}/mix.wav', '-filter_complex', f'[1:a]{LN},aresample=48000[a]',
    '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high',
    '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
    '-r', str(FPS), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', ARGS.out],
    stdin=subprocess.PIPE)
for k in range(TOTAL):
    buf = dec.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    base_rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
    if k < KS or not HAS_CARD:
        fr_ = compose(k, base_rgb, seq=True)
        if k == KS - 1: FROZEN = fr_
    else:
        fr_ = ending(k, base_rgb)
    enc.stdin.write(np.ascontiguousarray(fr_).tobytes())
    if k % 150 == 0: print('gfx frame', k, '/', TOTAL, flush=True)
enc.stdin.close(); enc.wait(); dec.kill()
g = GUARD
print(f"FACE GUARD: {g['checked']} frames checked, {g['front_hits']} with front graphics inside the face box, "
      f"{g['depth_hits']} with depth titles inside it ({g['fallback']} frames used a widened fallback face box)")
print('FACE GUARD', 'PASSED' if g['front_hits'] + g['depth_hits'] == 0 else 'FAILED')
print('done', ARGS.out)
