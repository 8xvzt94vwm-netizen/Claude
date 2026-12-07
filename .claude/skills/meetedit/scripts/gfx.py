#!/usr/bin/env python3
"""Step 4: Dr Meet Desai house style - kinetic serif captions, editorial motion graphics, SFX, final encode.

  gfx.py WORKDIR SPEC.json OUT.mp4 [--dry] [--preview 1.5,3.2,...] [--srt OUT.srt]

  --dry       resolve the spec, print caption groups, element timeline and layout warnings, write the SRT
  --preview   also render stills WORKDIR/prev_<t>.jpg and a tiled WORKDIR/previews.jpg
Without flags: full render to OUT.mp4 (+ OUT-captions.srt).

The look (palette, Libre Baskerville type, slate gradient, mask-rise motion, coral accents, SFX) is fixed
here on purpose; spec.json only says WHAT to show and WHEN. See references/graphics-spec.md.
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
SLATE = (15, 28, 32); SLATE2 = (28, 46, 52); CREAM = (250, 243, 232); CORAL = (219, 142, 94)
CORAL_L = (240, 182, 142); INK = (10, 18, 21)


def F(name, size): return ImageFont.truetype(f'{FONTS}/{name}', size)
@functools.lru_cache(maxsize=None)
def BOLD(s): return F('libre-baskerville-700-normal.ttf', s)
@functools.lru_cache(maxsize=None)
def BOLDI(s): return F('libre-baskerville-700-italic.ttf', s)
@functools.lru_cache(maxsize=None)
def REG(s): return F('libre-baskerville-400-normal.ttf', s)
@functools.lru_cache(maxsize=None)
def ITAL(s): return F('libre-baskerville-400-italic.ttf', s)


EMOJI_PATHS = ['/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf', '/usr/share/fonts/noto/NotoColorEmoji.ttf',
               '/usr/share/fonts/google-noto-emoji/NotoColorEmoji.ttf']
_ep = next((p for p in EMOJI_PATHS if os.path.exists(p)), None)
EMOJI_F = ImageFont.truetype(_ep, 109) if _ep else None


class SpecError(Exception):
    pass


# ================================================================ easing
def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_expo(x): x = cl(x); return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)
def e_out3(x): x = cl(x); return 1 - (1 - x) ** 3
def e_in3(x): x = cl(x); return x ** 3
def e_io(x): x = cl(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def e_back(x, s=1.6): x = cl(x) - 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k


# ================================================================ drawing helpers
SS = 4


def rrect(w, h, r, fill, outline=None, ow=0):
    img = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, w * SS - 1, h * SS - 1), r * SS, fill=fill, outline=outline,
                                          width=ow * SS)
    return img.resize((w, h), Image.LANCZOS)


def soft_shadow(img, blur=10, offset=(0, 6), alpha=0.55, pad=30):
    w, h = img.size
    out = Image.new('RGBA', (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', (w, h), INK + (0,))
    sh.putalpha(img.getchannel('A').point(lambda v: int(v * alpha)))
    layer = Image.new('RGBA', out.size, (0, 0, 0, 0))
    layer.paste(sh, (pad + offset[0], pad + offset[1]))
    out.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))
    out.alpha_composite(img, (pad, pad))
    out.info['pad'] = pad
    return out


@functools.lru_cache(maxsize=256)
def emoji(ch, size):
    if EMOJI_F is None: raise SpecError('Noto Color Emoji font missing: run scripts/setup.sh')
    img = Image.new('RGBA', (200, 200), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((100, 100), ch, font=EMOJI_F, embedded_color=True, anchor='mm')
    bb = img.getbbox()
    if not bb: raise SpecError(f'emoji {ch!r} did not render')
    img = img.crop(bb)
    return img.resize((size, max(1, round(size * img.height / img.width))), Image.LANCZOS)


def text_img(text, font, fill, pad=4):
    l, t, r, b = font.getbbox(text, anchor='ls')
    img = Image.new('RGBA', (r - l + 2 * pad, b - t + 2 * pad), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=font, fill=fill, anchor='ls')
    img.info['base'] = pad - t  # baseline y inside the image
    return img


def spaced(draw, x, y, text, font, fill, track):
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor='ls'); x += font.getlength(ch) + track
    return x


def spaced_len(text, font, track): return font.getlength(text) + track * len(text)


def wrap(text, font, maxw):
    lines, cur = [], ''
    for wd in text.split():
        t = (cur + ' ' + wd).strip()
        if cur and font.getlength(t) > maxw: lines.append(cur); cur = wd
        else: cur = t
    if cur: lines.append(cur)
    return lines


def with_alpha(s, alpha):
    if alpha >= 0.999: return s
    a = (np.asarray(s.getchannel('A'), dtype=np.float32) * alpha).astype(np.uint8)
    s = s.copy(); s.putalpha(Image.fromarray(a)); return s


def transform(spr, scale=1.0, alpha=1.0, rot=0.0):
    s = spr
    if rot: s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if abs(scale - 1) > 0.002:
        s = s.resize((max(1, round(s.width * scale)), max(1, round(s.height * scale))), Image.BICUBIC)
    return with_alpha(s, alpha)


def paste(canvas, s, x, y):
    x, y = round(x), round(y)
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(s.width, W - x), min(s.height, H - y)
    if sx1 <= sx0 or sy1 <= sy0: return
    if (sx0, sy0, sx1, sy1) != (0, 0, s.width, s.height): s = s.crop((sx0, sy0, sx1, sy1))
    canvas.alpha_composite(s, (max(0, x), max(0, y)))


def place(canvas, spr, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if alpha <= 0.004 or scale <= 0.02: return
    s = transform(spr, scale, alpha, rot)
    paste(canvas, s, cx - s.width / 2, cy - s.height / 2)


def mask_rise(canvas, spr, x, y, k, alpha=1.0, travel=None):
    """Signature move: the sprite rises into view from behind an invisible line at its own bottom edge."""
    if k <= 0 or alpha <= 0.004: return
    travel = spr.height if travel is None else travel
    dy = (1 - k) * travel
    vis = int(round(spr.height - dy))
    if vis <= 0: return
    s = spr.crop((0, 0, spr.width, vis)) if vis < spr.height else spr
    paste(canvas, with_alpha(s, alpha), x, y + dy)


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
    return words[hits[occ]:hits[occ] + len(toks)]


DEF_OFF = {'in': -0.06, 'out': 0.10, 'at': 0.0}


def T(ref, kind='in'):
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


SFX = []   # (time, kind)
WARN = []


# ================================================================ element base
class Element:
    """t_in/t_out window, a bounding box for layout checks, and draw(canvas, t)."""
    group = None

    def __init__(self, name, t_in, t_out, box, d_out=0.22, sfx='click'):
        self.name, self.t_in, self.t_out, self.box, self.d_out = name, t_in, t_out, box, d_out
        if sfx and sfx != 'none': SFX.append((t_in, sfx))
        if t_out <= t_in: WARN.append(f'{name}: leaves ({t_out:.2f}s) before it enters ({t_in:.2f}s)')

    def alive(self, t): return self.t_in <= t <= self.t_out + self.d_out

    def exit_k(self, t):  # 0 while on screen, -> 1 during the exit
        return cl((t - self.t_out) / self.d_out) if t > self.t_out else 0.0


class SpriteEl(Element):
    """A pre-rendered (or per-frame) sprite with one of the house entrances."""

    def __init__(self, name, spr, cx, cy, t_in, t_out, anim='rise', d_in=0.42, d_out=0.22, rot=0.0, sfx='click',
                 group=None):
        self.spr, self.cx, self.cy, self.anim, self.d_in, self.rot = spr, cx, cy, anim, d_in, rot
        s = spr(t_in + d_in) if callable(spr) else spr
        pad = s.info.get('pad', 0)
        box = (cx - s.width / 2 + pad, cy - s.height / 2 + pad, cx + s.width / 2 - pad, cy + s.height / 2 - pad)
        super().__init__(name, t_in, t_out, box, d_out, sfx)
        self.group = group

    def draw(self, canvas, t):
        if not self.alive(t): return
        p = (t - self.t_in) / self.d_in
        q = self.exit_k(t)
        spr = self.spr(t) if callable(self.spr) else self.spr
        if spr is None: return
        alpha = 1 - e_in3(q)
        if self.anim == 'rise':        # mask rise + settle from 1.04
            k = e_expo(p)
            s = transform(spr, 1.04 - 0.04 * k, 1.0, self.rot)
            if q > 0:
                place(canvas, spr, self.cx, self.cy + 40 * e_in3(q), 1.0, alpha, self.rot)
            else:
                mask_rise(canvas, s, self.cx - s.width / 2, self.cy - s.height / 2, k, cl(p * 4), travel=s.height * 0.55)
        elif self.anim == 'slam':      # big -> 1 with ghost trails
            k = e_expo(p)
            sc = 1.6 - 0.6 * k
            if k < 0.97:
                for g, ga in ((0.22, 0.22), (0.45, 0.10)):
                    place(canvas, spr, self.cx, self.cy, sc + g * (1 - k), ga * alpha * cl(p * 3), self.rot)
            place(canvas, spr, self.cx, self.cy, sc * (1 - 0.12 * e_in3(q)), alpha * cl(p * 4), self.rot)
        elif self.anim == 'swing':     # pop with rotation settle
            k = e_back(cl(p))
            place(canvas, spr, self.cx, self.cy + 30 * e_in3(q), 0.7 + 0.3 * k, alpha * cl(p * 3),
                  self.rot + (-8) * (1 - e_expo(p)))
        elif self.anim == 'spin':      # emoji: spin in, then a gentle float
            k = e_expo(p)
            bob = 6 * math.sin((t - self.t_in) * 2 * math.pi / 1.6) * e_io(p)
            place(canvas, spr, self.cx, self.cy + bob + 30 * e_in3(q), 0.3 + 0.7 * k * (1 - 0.2 * e_in3(q)),
                  alpha * cl(p * 3), self.rot - 40 * (1 - k))
        elif self.anim == 'slide':     # from the right with a mask edge at the left
            k = e_expo(p)
            dx = 90 * (1 - k) - 60 * e_in3(q)
            place(canvas, spr, self.cx + dx, self.cy, 1.0, alpha * cl(p * 3), self.rot)


def panel(w, h):
    """Editorial card: deep slate, faint inner rule."""
    img = rrect(w, h, 30, SLATE + (232,))
    ImageDraw.Draw(img).rounded_rectangle((6, 6, w - 7, h - 7), 25, outline=CREAM + (28,), width=2)
    return img


def draw_rule(img, x0, x1, y, k, color=CORAL, th=4):
    if k <= 0: return
    ImageDraw.Draw(img).rectangle((x0, y, x0 + (x1 - x0) * k, y + th - 1), fill=color + (255,))


ELEMENTS = []


# ================================================================ brand tag (top-left, whole video)
brand = SPEC.get('brand', {'text': 'Dr Meet Desai'})
BRAND = None
if brand:
    bt = text_img(brand.get('text', 'Dr Meet Desai'), BOLD(30), CREAM, pad=4)
    BRAND = soft_shadow(bt, blur=6, offset=(0, 2), alpha=0.6, pad=14)


def draw_brand(canvas, t):
    if BRAND is None or t >= SPEECH_END: return
    k = e_expo((t - 0.10) / 0.5)
    if k <= 0: return
    d = ImageDraw.Draw(canvas)
    d.rectangle((60, 128, 60 + 34 * k, 131), fill=CREAM + (230,))
    mask_rise(canvas, BRAND, 108 - 14, 108 - 14 - 13, e_expo((t - 0.25) / 0.45), travel=BRAND.height * 0.6)


# ================================================================ bottom gradient (like the reference edit)
_g = np.zeros((H, 1), np.float32)
ys = np.arange(H)
_g[:, 0] = np.clip((ys - 820) / 620, 0, 1) ** 1.3 * 0.84 + np.clip((ys - 1500) / 400, 0, 1) * 0.12
GRAD = Image.new('RGBA', (W, H), SLATE + (0,))
GRAD.putalpha(Image.fromarray((np.repeat(_g, W, 1) * 255).astype(np.uint8)))


# ================================================================ hook headline
hook_spec = SPEC.get('hook')
HOOK_N = 0
hook_cue = None
HOOK_ELS = []
if hook_spec:
    HOOK_N = int(hook_spec.get('words', len(hook_spec.get('display', []))))
    hook = words[:HOOK_N]
    disp = hook_spec.get('display') or [w['text'].rstrip('.,;:') for w in hook]
    if not hook_spec.get('display') and disp: disp[0] = disp[0][:1].upper() + disp[0][1:]
    if len(disp) != HOOK_N: raise SpecError('hook.display must have one entry per hook word')
    accent_from = hook_spec.get('accent_from', HOOK_N - 2 if HOOK_N >= 4 else HOOK_N - 1)
    lines = hook_spec.get('lines')
    size = 96
    if not lines:
        f = BOLD(size); wd = [f.getlength(x) for x in disp]
        if HOOK_N <= 3: lines = [list(range(HOOK_N))]
        else:
            best = min(range(1, HOOK_N), key=lambda k: abs(sum(wd[:k]) - sum(wd[k:])))
            lines = [list(range(best)), list(range(best, HOOK_N))]

    def hf(i): return BOLDI(size) if i >= accent_from else BOLD(size)
    SP = 24
    while size > 56 and max(sum(hf(i).getlength(disp[i]) for i in ln) + SP * (len(ln) - 1) for ln in lines) > 960:
        size -= 4
    kick = hook_spec.get('kicker')
    hook_out = T(hook_spec['out'], 'out') if hook_spec.get('out') is not None else (
        words[HOOK_N]['t0'] - 0.12 if HOOK_N < len(words) else SPEECH_END)
    LH = int(size * 1.18)
    y0 = 1330 - (len(lines) - 1) * LH // 2

    class HookWord(Element):
        def __init__(self, i, x, base_y, delay_out):
            fill = CORAL if i >= accent_from else CREAM
            im = text_img(disp[i], hf(i), fill, pad=6)
            self.spr = soft_shadow(im, blur=12, offset=(0, 6), alpha=0.6, pad=26)
            self.x = x - 26 - 6; self.y = base_y - im.info['base'] - 26
            self.delay_out = delay_out
            super().__init__(f'hook:{disp[i]}', hook[i]['t0'] - 0.06, hook_out + delay_out, (0, 0, 0, 0),
                             d_out=0.18, sfx='thump' if i == 0 else None)
            self.group = 'hook'

        def draw(self, canvas, t):
            if not self.alive(t): return
            k = e_expo((t - self.t_in) / 0.34)
            q = self.exit_k(t)
            if q > 0:  # sink back behind the line
                mask_rise(canvas, self.spr, self.x, self.y, 1 - e_in3(q), 1.0, travel=self.spr.height * 0.7)
            else:
                mask_rise(canvas, self.spr, self.x, self.y, k, cl(k * 3), travel=self.spr.height * 0.7)

    last_line_box = None
    for li, idxs in enumerate(lines):
        widths = [hf(i).getlength(disp[i]) for i in idxs]
        total = sum(widths) + SP * (len(idxs) - 1)
        x = W / 2 - total / 2; by = y0 + li * LH
        for j, (i, wdt) in enumerate(zip(idxs, widths)):
            HOOK_ELS.append(HookWord(i, x, by, 0.02 * (li * 3 + j)))
            x += wdt + SP
        last_line_box = (W / 2 - total / 2, by, W / 2 + total / 2)
    # coral swash under the last line, drawn once the last hook word lands
    sw_t = hook[-1]['t0'] + 0.10
    SFX.append((sw_t, 'swipe'))
    kick_spr = None
    if kick:
        kf = BOLD(32)
        kick_img = Image.new('RGBA', (int(spaced_len(kick.upper(), kf, 7)) + 100, 60), (0, 0, 0, 0))
        kd = ImageDraw.Draw(kick_img)
        kd.rectangle((10, 32, 46, 35), fill=CORAL)
        xe = spaced(kd, 60, 44, kick.upper(), kf, CORAL, 7)
        kd.rectangle((xe + 8, 32, xe + 44, 35), fill=CORAL)
        kick_spr = soft_shadow(kick_img, blur=8, offset=(0, 3), alpha=0.6, pad=16)

    def draw_hook_extras(canvas, t):
        if t > hook_out + 0.3: return
        q = cl((t - hook_out) / 0.18)
        if kick_spr is not None:
            k = e_expo((t - (hook[0]['t0'] - 0.3)) / 0.4)
            mask_rise(canvas, kick_spr, W / 2 - kick_spr.width / 2, y0 - size - 96, k * (1 - e_in3(q)),
                      travel=kick_spr.height * 0.6)
        x0, by, x1 = last_line_box
        k = e_io((t - sw_t) / 0.38) * (1 - e_in3(q))
        if k <= 0: return
        # a gently curved hand-drawn underline
        img = Image.new('RGBA', (W * 2, 80 * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        n = 40; pts = []
        for s_ in range(n + 1):
            u = s_ / n * k
            px = lerp(x0 - 10, x1 + 10, u); py = 30 + 14 * math.sin(math.pi * u) - 6 * u
            pts.append((px * 2, py * 2))
        if len(pts) > 1: d.line(pts, fill=CORAL + (255,), width=8, joint='curve')
        img = img.resize((W, 80), Image.LANCZOS)
        canvas.alpha_composite(img, (0, int(by + 22)))
    hook_cue = (hook[0]['t0'], ' '.join(disp))
else:
    def draw_hook_extras(canvas, t): return


# ================================================================ captions: kinetic serif, word by word
cap_spec = SPEC.get('captions', {})
EMPH_W, EMPH_P = set(), []
for e in cap_spec.get('emphasis', []):
    toks = [norm_word(x) for x in e.split()]
    (EMPH_P.append(toks) if len(toks) > 1 else EMPH_W.add(toks[0]))
CAP_SIZE = 72
CAP_Y = 1480            # baseline of the caption line
CAP_MAXW = 940
SPACE = 20

caps = words[HOOK_N:]
for w in caps:
    d = fixes.get(w['n'], w['text']).replace("'", '’').rstrip('.,;:')
    w['disp'] = d
    w['emph'] = w['n'] in EMPH_W
if caps and not hook_spec: caps[0]['disp'] = caps[0]['disp'][:1].upper() + caps[0]['disp'][1:]
for toks in EMPH_P:
    for i in range(len(caps) - len(toks) + 1):
        if [w['n'] for w in caps[i:i + len(toks)]] == toks:
            for w in caps[i:i + len(toks)]: w['emph'] = True


def wfont(w): return BOLDI(CAP_SIZE) if w['emph'] else BOLD(CAP_SIZE)


WEAK = {'a', 'an', 'the', 'and', 'to', 'as', 'for', 'your', 'of', 'my', 'what', 'you', 'is', 'it', 'so', 'but',
        'that', 'in', 'on', 'at', 'with', 'or', 'if', 'be', 'are', 'i', 'we', 'our', 'this', 'its', 'it’s', 'from',
        'before', 'after', 'about', 'around', 'into', 'than', 'by', 'their', 'his', 'her', 'very', 'more'}
BREAK_BEFORE = {'and', 'but', 'so', 'because', 'before', 'after', 'when', 'if', 'with', 'or', 'which', 'that',
                'to', 'like', 'until', 'while'}


def cw(ws): return sum(wfont(x).getlength(x['disp']) for x in ws) + SPACE * (len(ws) - 1)
def cc(ws): return len(''.join(x['disp'] for x in ws))
def fits(g): return cw(g) <= CAP_MAXW and cc(g) <= 24 and len(g) <= 5


def group_cost(g, nxt, phrase_len):
    if not fits(g): return 1e9
    c = 2.0 + abs(cc(g) - 15) / 6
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
    """Each word rises in from a mask as it is spoken; a coral underline follows the active word."""

    def __init__(self, ws):
        self.ws = ws
        widths = [wfont(w).getlength(w['disp']) for w in ws]
        total = sum(widths) + SPACE * (len(ws) - 1)
        x = W / 2 - total / 2
        self.items = []
        for w, wd in zip(ws, widths):
            im = text_img(w['disp'], wfont(w), CORAL if w['emph'] else CREAM, pad=6)
            spr = soft_shadow(im, blur=9, offset=(0, 5), alpha=0.65, pad=20)
            self.items.append((w, spr, x - 6 - 20, CAP_Y - im.info['base'] - 20, x, x + wd))
            x += wd + SPACE
        self.t_in = ws[0]['t0'] - 0.06

    def draw(self, canvas, t):
        tail = 0.16 if self.fade_out else 0.0
        if not (self.t_in <= t < self.t_out + tail): return
        q = cl((t - self.t_out) / 0.16) if (self.fade_out and t >= self.t_out) else 0.0
        lift = -18 * e_in3(q); alpha = 1 - q
        act = -1
        for i, (w, spr, x, y, a, b) in enumerate(self.items):
            ts = w['t0'] - 0.07
            if t < ts: continue
            act = i
            k = e_expo((t - ts) / 0.26)
            mask_rise(canvas, spr, x, y + lift, k, alpha * cl(k * 2.5), travel=spr.height * 0.55)
        if act >= 0:  # underline
            w, _, _, _, a1, b1 = self.items[act]
            if act > 0:
                a0, b0 = self.items[act - 1][4], self.items[act - 1][5]
            else:
                a0, b0 = a1, a1
            k = e_expo((t - (w['t0'] - 0.07)) / 0.18)
            ua, ub = lerp(a0, a1, k), lerp(b0, b1, k)
            uy = CAP_Y + 16 + lift
            ImageDraw.Draw(canvas).rounded_rectangle((ua, uy, ub, uy + 5), 2,
                                                     fill=CORAL + (int(255 * alpha),))


CHUNKS = [Chunk(c) for c in chunks]
for i, ch in enumerate(CHUNKS):
    nxt = CHUNKS[i + 1].t_in if i + 1 < len(CHUNKS) else None
    ch.fade_out = not (nxt is not None and nxt - ch.ws[-1]['t1'] < 0.6)
    ch.t_out = min(ch.ws[-1]['t1'] + 0.25 if ch.fade_out else nxt, SPEECH_END)


# ================================================================ element builders
TOP_Y = 1110  # default centre of the graphics 'stage' (on the desk, below the face, above the captions)


def b_name_tag(s, nm):
    title, sub = s.get('title', 'Dr Meet Desai'), s.get('subtitle', '')
    t_in, t_out = T(s['in'], 'in'), T(s['out'], 'out')
    x0, y0 = s.get('x', 70), s.get('y', 250)
    ti = soft_shadow(text_img(title, BOLD(60), CREAM, pad=6), blur=10, alpha=0.6, pad=20)
    si = soft_shadow(text_img(sub, ITAL(36), CORAL_L, pad=6), blur=8, alpha=0.6, pad=16) if sub else None
    wbox = max(ti.width, si.width if si else 0)

    class NameTag(Element):
        def draw(self, canvas, t):
            if not self.alive(t): return
            q = self.exit_k(t)
            kb = e_expo((t - t_in) / 0.35) * (1 - e_in3(q))
            d = ImageDraw.Draw(canvas)
            bh = 128 if si else 84
            d.rectangle((x0, y0, x0 + 6, y0 + bh * kb), fill=CORAL + (255,))
            kt = e_expo((t - t_in - 0.12) / 0.45)
            for spr, yy, dl in ((ti, y0 - 18, 0.0), (si, y0 + 62, 0.08)):
                if spr is None: continue
                k = e_expo((t - t_in - 0.12 - dl) / 0.45) * (1 - e_in3(q))
                vis = int(spr.width * k)
                if vis > 2:  # slides out from behind the coral bar
                    off = (1 - k) * -spr.width * 0.35
                    paste(canvas, spr.crop((spr.width - vis, 0, spr.width, spr.height)), x0 + 14 + off * 0, yy)
    return [NameTag(nm, t_in, t_out, (x0, y0 - 10, x0 + 20 + wbox, y0 + 140), d_out=0.25, sfx=s.get('sfx', 'swipe'))]


def card_sprite(w, h, draw_fn):
    def render(t):
        img = panel(w, h)
        draw_fn(img, t)
        return soft_shadow(img, blur=18, offset=(0, 10), alpha=0.45, pad=40)
    return render


def b_stat(s, nm):
    val = str(s['value']); pre, suf = s.get('prefix', ''), s.get('suffix', '')
    label = s.get('label', '')
    t_in, t_out = T(s['in'], 'in'), T(s['out'], 'out')
    num = re.fullmatch(r'\d+(\.\d+)?', val)
    fb = BOLD(170); fs = BOLDI(84)
    lab_lines = wrap(label, ITAL(42), 760)
    w = int(max(620, fb.getlength(pre + val) + fs.getlength(suf) + 120,
                max([ITAL(42).getlength(x) for x in lab_lines] + [0]) + 120))
    h = 250 + 56 * len(lab_lines)
    t_count = t_in + 0.12
    if num:
        for k in range(8): SFX.append((t_count + k * 0.075, 'tick'))

    def draw_fn(img, t):
        d = ImageDraw.Draw(img)
        draw_rule(img, 50, w - 50, 40, e_io((t - t_in) / 0.5))
        if num:
            v = float(val) * e_out3((t - t_count) / 0.7)
            shown = f'{v:.{len(val.split(".")[1])}f}' if '.' in val else f'{int(round(v))}'
        else:
            shown = val
        txt = pre + shown
        tw = fb.getlength(pre + val) + fs.getlength(suf)
        x = w / 2 - tw / 2
        d.text((x, 210), txt, font=fb, fill=CORAL, anchor='ls')
        d.text((x + fb.getlength(pre + val) + 6, 210), suf, font=fs, fill=CORAL_L, anchor='ls')
        for i, ln in enumerate(lab_lines):
            k = e_expo((t - t_in - 0.35 - 0.08 * i) / 0.4)
            if k > 0:
                li = with_alpha(text_img(ln, ITAL(42), CREAM, pad=4), k)
                img.alpha_composite(li, (int(w / 2 - li.width / 2), int(232 + 56 * i + 20 * (1 - k))))
    return [SpriteEl(nm, card_sprite(w, h, draw_fn), s.get('x', W / 2), s.get('y', TOP_Y), t_in, t_out,
                     sfx=s.get('sfx', 'thump'))]


def b_list(s, nm):
    items = s['items']; title = s.get('title', '')
    t_out = T(s['out'], 'out')
    ins = [T(it['in'], 'in') for it in items]
    fnum, ftxt = BOLDI(44), BOLD(50)
    while max(ftxt.getlength(it['text']) for it in items) > 680 and ftxt.size > 34: ftxt = BOLD(ftxt.size - 2)
    w = 860; row = 92; top = 96 if title else 40
    h_full = top + row * len(items) + 30
    t0 = min(ins) - 0.10
    for t_ in ins[1:]: SFX.append((t_, 'click'))

    def render(t):
        n_vis = sum(1 for t_ in ins if t >= t_)
        grow = sum(e_expo((t - t_) / 0.35) for t_ in ins)
        h = int(top + row * max(0.6, grow) + 30)
        img = panel(w, max(h, 120))
        d = ImageDraw.Draw(img)
        if title:
            spaced(d, 50, 64, title.upper(), REG(28), CORAL_L, 4)
        for i, (it, t_) in enumerate(zip(items, ins)):
            k = e_expo((t - t_) / 0.38)
            if k <= 0: continue
            y = top + row * i + 62
            dx = 70 * (1 - k)
            a = int(255 * cl(k * 2))
            d.text((50 + dx, y), f'{i + 1:02d}', font=fnum, fill=CORAL + (a,), anchor='ls')
            d.text((140 + dx, y), it['text'], font=ftxt, fill=CREAM + (a,), anchor='ls')
            if i < len(items) - 1:
                draw_rule(img, 50, w - 50, y + 24, e_io((t - t_ - 0.1) / 0.4), color=(70, 92, 98), th=2)
        return soft_shadow(img, blur=18, offset=(0, 10), alpha=0.45, pad=40)
    y = s.get('y', TOP_Y)

    class ListEl(SpriteEl):
        def draw(self, canvas, t):  # anchor at the top edge so the card grows downward
            if not self.alive(t): return
            spr = render(t)
            q = self.exit_k(t)
            k = e_expo((t - self.t_in) / 0.35)
            top_y = self.cy - h_full / 2 - 40
            if q > 0:
                paste(canvas, with_alpha(spr, 1 - e_in3(q)), W / 2 - spr.width / 2, top_y + 40 * e_in3(q))
            else:
                mask_rise(canvas, spr, W / 2 - spr.width / 2, top_y, k, cl(k * 3), travel=120)
    el = ListEl(nm, render, s.get('x', W / 2), y, t0, t_out, sfx=s.get('sfx', 'click'))
    el.box = (W / 2 - w / 2, y - h_full / 2, W / 2 + w / 2, y + h_full / 2)
    return [el]


def b_keyword(s, nm):
    f = BOLDI(s.get('size', 140)) if s.get('italic', True) else BOLD(s.get('size', 140))
    im = text_img(s['text'], f, CORAL if s.get('color', 'coral') == 'coral' else CREAM, pad=8)
    if im.width > 1000: WARN.append(f'{nm}: keyword is {im.width}px wide; use a smaller size')
    spr = soft_shadow(im, blur=14, offset=(0, 8), alpha=0.6, pad=30)
    return [SpriteEl(nm, spr, s.get('x', W / 2), s.get('y', TOP_Y), T(s['in'], 'in'), T(s['out'], 'out'),
                     anim='slam', d_in=0.28, d_out=0.18, rot=s.get('rot', 0), sfx=s.get('sfx', 'thump'))]


def b_strike(s, nm):
    f = BOLD(s.get('size', 64))
    lines = wrap(s['text'], f, 860)
    t_in, t_out = T(s['in'], 'in'), T(s['out'], 'out')
    t_st = T(s['at'], 'at') if 'at' in s else t_in + 0.6
    SFX.append((t_st, 'swipe'))
    lh = int(f.size * 1.3); w = int(max(f.getlength(x) for x in lines) + 40); h = lh * len(lines) + 30

    def render(t):
        img = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
        k = e_io((t - t_st) / 0.32)
        dim = int(255 * (1 - 0.45 * k))
        for i, ln in enumerate(lines):
            lw = f.getlength(ln); x = (w - lw) / 2; y = 20 + lh * (i + 1) - lh * 0.3
            d.text((x, y), ln, font=f, fill=CREAM + (dim,), anchor='ls')
            ki = cl(k * len(lines) - i)
            if ki > 0:
                d.rectangle((x - 8, y - f.size * 0.33, x - 8 + (lw + 16) * ki, y - f.size * 0.33 + 6),
                            fill=CORAL + (255,))
        return soft_shadow(img, blur=10, offset=(0, 5), alpha=0.65, pad=26)
    return [SpriteEl(nm, render, s.get('x', W / 2), s.get('y', TOP_Y), t_in, t_out, sfx=s.get('sfx', 'click'))]


def chip(text, emo=None):
    f = BOLD(40)
    tw = f.getlength(text); ex = 74 if emo else 34
    w, h = int(ex + tw + 36), 86
    img = rrect(w, h, h // 2, SLATE + (236,), outline=CORAL + (255,), ow=3)
    if emo:
        e = emoji(emo, 46); img.alpha_composite(e, (24, (h - e.height) // 2))
    ImageDraw.Draw(img).text((ex, h / 2 + 14), text, font=f, fill=CREAM, anchor='ls')
    return soft_shadow(img, blur=12, offset=(0, 6), alpha=0.45, pad=28)


def b_chips(s, nm):
    items = s['items']; t_out = T(s['out'], 'out'); y0 = s.get('y', TOP_Y - 55)
    sprs = [chip(it['text'], it.get('emoji')) for it in items]
    rows, cur, cw_ = [], [], 0
    for i, sp in enumerate(sprs):
        vw = sp.width - 56
        if cur and cw_ + 20 + vw > 960: rows.append(cur); cur, cw_ = [], 0
        cur.append(i); cw_ += (20 if len(cur) > 1 else 0) + vw
    if cur: rows.append(cur)
    els = []
    for r, idxs in enumerate(rows):
        tot = sum(sprs[i].width - 56 for i in idxs) + 20 * (len(idxs) - 1)
        x = W / 2 - tot / 2
        for i in idxs:
            vw = sprs[i].width - 56
            els.append(SpriteEl(f'{nm}:{items[i]["text"]}', sprs[i], x + vw / 2, y0 + r * 110, T(items[i]['in'], 'in'),
                                t_out + 0.03 * len(els), anim='swing', d_in=0.36, sfx=s.get('sfx', 'click'), group=nm))
            x += vw + 20
    return els


def b_ring(s, nm):
    val = float(s.get('value', 100)); center = s.get('center', f'{int(val)}%'); label = s.get('label', '')
    t_in, t_out = T(s['in'], 'in'), T(s['out'], 'out')
    D = 300; w = 760 if label else 420; h = 420 if not label else 470
    fc = BOLD(84)
    while fc.getlength(center) > D - 70 and fc.size > 40: fc = BOLD(fc.size - 4)
    lab_lines = wrap(label, ITAL(40), w - 100) if label else []

    def draw_fn(img, t):
        k = e_io((t - t_in - 0.15) / 0.8) * val / 100
        cx = w / 2; cy = 40 + D / 2
        big = Image.new('RGBA', (D * SS, D * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
        d.ellipse((10 * SS, 10 * SS, (D - 10) * SS, (D - 10) * SS), outline=CREAM + (50,), width=14 * SS)
        if k > 0:
            d.arc((10 * SS, 10 * SS, (D - 10) * SS, (D - 10) * SS), -90, -90 + 360 * k, fill=CORAL + (255,),
                  width=14 * SS)
        img.alpha_composite(big.resize((D, D), Image.LANCZOS), (int(cx - D / 2), 40))
        a = int(255 * cl((t - t_in - 0.3) / 0.3))
        ImageDraw.Draw(img).text((cx, cy + fc.size * 0.35), center, font=fc, fill=CREAM + (a,), anchor='ms')
        for i, ln in enumerate(lab_lines):
            kk = e_expo((t - t_in - 0.5 - 0.08 * i) / 0.4)
            if kk > 0:
                li = with_alpha(text_img(ln, ITAL(40), CORAL_L, pad=4), kk)
                img.alpha_composite(li, (int(w / 2 - li.width / 2), int(D + 60 + 52 * i + 16 * (1 - kk))))
    h = 40 + D + 30 + 52 * len(lab_lines) + 20
    return [SpriteEl(nm, card_sprite(w, h, draw_fn), s.get('x', W / 2), s.get('y', TOP_Y), t_in, t_out,
                     sfx=s.get('sfx', 'swipe'))]


def b_quote(s, nm):
    t_in, t_out = T(s['in'], 'in'), T(s['out'], 'out')
    f = ITAL(50)
    lines = wrap(s['text'], f, 760)
    w = 880; h = 120 + 66 * len(lines) + 40

    def draw_fn(img, t):
        d = ImageDraw.Draw(img)
        kq = e_back(cl((t - t_in) / 0.4))
        qi = text_img('“', BOLDI(200), CORAL, pad=4)
        qi = transform(qi, max(0.05, kq), cl((t - t_in) / 0.2))
        img.alpha_composite(qi, (int(70 - qi.width / 2 + 20), int(70 - qi.height / 2 + 30)))
        for i, ln in enumerate(lines):
            k = e_expo((t - t_in - 0.25 - 0.12 * i) / 0.45)
            if k > 0:
                li = with_alpha(text_img(ln, f, CREAM, pad=4), k)
                img.alpha_composite(li, (int(w / 2 - li.width / 2), int(120 + 66 * i + 24 * (1 - k))))
        if s.get('by'):
            k = e_expo((t - t_in - 0.4 - 0.12 * len(lines)) / 0.4)
            if k > 0:
                bi = with_alpha(text_img('— ' + s['by'], REG(32), CORAL_L, pad=4), k)
                img.alpha_composite(bi, (int(w - 60 - bi.width), int(h - 62)))
    if s.get('by'): h += 40
    return [SpriteEl(nm, card_sprite(w, h, draw_fn), s.get('x', W / 2), s.get('y', TOP_Y), t_in, t_out,
                     sfx=s.get('sfx', 'swipe'))]


def b_timeline(s, nm):
    nodes = s['nodes']
    if not 2 <= len(nodes) <= 5: raise SpecError('timeline needs 2-5 nodes')
    t_in, t_out = T(s['in'], 'in'), T(s['out'], 'out')
    w, h = 920, 300
    xs = [110 + i * (700 / (len(nodes) - 1)) for i in range(len(nodes))]
    ts = [T(n['at'], 'at') for n in nodes]
    for t_ in ts: SFX.append((t_, 'tick'))
    lf = BOLD(40 if len(nodes) <= 3 else 32)
    title = s.get('title', '')

    def draw_fn(img, t):
        d = ImageDraw.Draw(img)
        if title: spaced(d, 50, 66, title.upper(), REG(28), CORAL_L, 4)
        draw_rule(img, xs[0], xs[-1], 150, e_io((t - t_in) / 0.5), color=(70, 92, 98), th=3)
        xe = xs[0]
        for i in range(1, len(xs)):
            k = e_io((t - (ts[i] - 0.25)) / 0.25)
            if k > 0: xe = lerp(xs[i - 1], xs[i], k)
        if t >= ts[0] and xe > xs[0]: d.rectangle((xs[0], 150, xe, 153), fill=CORAL)
        for x, t_, n in zip(xs, ts, nodes):
            p = (t - t_) / 0.35
            if p <= 0: continue
            r = 14 * e_back(cl(p), 2.2)
            ring = 14 + 26 * e_out3(cl(p * 1.2)); ra = int(160 * (1 - cl(p * 1.2)))
            if ra > 0: d.ellipse((x - ring, 151.5 - ring, x + ring, 151.5 + ring), outline=CORAL + (ra,), width=3)
            d.ellipse((x - r, 151.5 - r, x + r, 151.5 + r), fill=CORAL)
            k = e_expo(p)
            li = with_alpha(text_img(n['label'], lf, CREAM, pad=4), k)
            img.alpha_composite(li, (int(x - li.width / 2), int(196 + 24 * (1 - k))))
    return [SpriteEl(nm, card_sprite(w, h, draw_fn), s.get('x', W / 2), s.get('y', TOP_Y), t_in, t_out,
                     sfx=s.get('sfx', 'swipe'))]


def b_emoji(s, nm):
    spr = soft_shadow(emoji(s['char'], s.get('size', 150)), blur=12, alpha=0.4, pad=28)
    return [SpriteEl(nm, spr, s.get('x', W / 2), s.get('y', TOP_Y), T(s['in'], 'in'), T(s['out'], 'out'),
                     anim='spin', d_in=0.45, d_out=0.2, rot=s.get('rot', 0), sfx=s.get('sfx', 'pop'))]


def b_image(s, nm):
    p = Path(s['path'])
    if not p.is_absolute(): p = Path(ARGS.spec).resolve().parent / p
    im = Image.open(p).convert('RGBA')
    wd = s.get('width', 420); im = im.resize((wd, round(wd * im.height / im.width)), Image.LANCZOS)
    spr = soft_shadow(im, blur=16, offset=(0, 12), alpha=0.45, pad=36)
    return [SpriteEl(nm, spr, s.get('x', W / 2), s.get('y', TOP_Y), T(s['in'], 'in'), T(s['out'], 'out'),
                     anim=s.get('anim', 'swing'), d_in=0.42, rot=s.get('rot', 0), sfx=s.get('sfx', 'pop'))]


BUILDERS = dict(name_tag=b_name_tag, stat=b_stat, list=b_list, keyword=b_keyword, strike=b_strike, chips=b_chips,
                ring=b_ring, quote=b_quote, timeline=b_timeline, emoji=b_emoji, image=b_image)

try:
    for k, s in enumerate(SPEC.get('elements', [])):
        typ = s.get('type')
        if typ not in BUILDERS: raise SpecError(f'unknown element type {typ!r}; known: {", ".join(BUILDERS)}')
        ELEMENTS += BUILDERS[typ](s, f'{k}:{typ}')
except (SpecError, KeyError) as ex:
    sys.exit(f'SPEC ERROR: {ex}')

# ---------------------------------------------------------------- layout checks
for i, a in enumerate(ELEMENTS):
    if a.box[3] > 1385:
        WARN.append(f'{a.name}: reaches y={a.box[3]:.0f}, into the caption band (keep graphics above y~1380)')
    if a.box[1] < 150:
        WARN.append(f'{a.name}: reaches y={a.box[1]:.0f}, under the brand tag')
    elif 300 < a.box[1] < 760 and 'name_tag' not in a.name:
        WARN.append(f'{a.name}: top edge at y={a.box[1]:.0f} may cover the face; check the preview')
    for b in ELEMENTS[i + 1:]:
        if a.group and a.group == b.group: continue
        t_ov = min(a.t_out, b.t_out) - max(a.t_in, b.t_in)
        x_ov = min(a.box[2], b.box[2]) - max(a.box[0], b.box[0])
        y_ov = min(a.box[3], b.box[3]) - max(a.box[1], b.box[1])
        if t_ov > 0.05 and x_ov > 10 and y_ov > 10:
            WARN.append(f'OVERLAP {a.name} and {b.name} for {t_ov:.2f}s')


# ================================================================ iris into the end card
IRIS_T = SPEECH_END
if HAS_CARD:
    SFX.append((IRIS_T - 0.45, 'riser')); SFX.append((IRIS_T, 'thump'))
R_MAX = math.hypot(W / 2, H / 2) + 10


def draw_iris(canvas, t):
    if not HAS_CARD: return
    d = ImageDraw.Draw(canvas)
    k_in = e_in3((t - (IRIS_T - 0.30)) / 0.30)     # coral disc grows to fill the frame
    if t < IRIS_T:
        if k_in > 0:
            r = R_MAX * k_in
            d.ellipse((W / 2 - r, H * 0.45 - r * 1.15, W / 2 + r, H * 0.45 + r * 1.15), fill=CORAL + (255,))
        return
    k_out = e_expo((t - IRIS_T) / 0.45)              # then a hole opens, revealing the card
    if k_out >= 1: return
    big = Image.new('L', (W // 2, H // 2), 255)
    r = R_MAX * 1.2 * k_out / 2
    ImageDraw.Draw(big).ellipse((W / 4 - r, H * 0.225 - r, W / 4 + r, H * 0.225 + r), fill=0)
    m = big.resize((W, H), Image.BILINEAR)
    layer = Image.new('RGBA', (W, H), CORAL + (255,)); layer.putalpha(m)
    canvas.alpha_composite(layer)


def render(t):
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if t < SPEECH_END or not HAS_CARD:
        canvas.alpha_composite(GRAD)
        draw_brand(canvas, t)
        for e in HOOK_ELS: e.draw(canvas, t)
        draw_hook_extras(canvas, t)
        if t < SPEECH_END:
            for ch in CHUNKS: ch.draw(canvas, t)
        for el in ELEMENTS: el.draw(canvas, t)
    draw_iris(canvas, t)
    return canvas


# ================================================================ SRT
def ts(t):
    ms = int(round(max(0, t) * 1000))
    return f'{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}'


def write_srt(path):
    cues = []
    if hook_cue: cues.append([hook_cue[0] - 0.05, None, hook_cue[1]])
    for ch in CHUNKS:
        cues.append([ch.t_in + 0.01, ch.t_out + (0.16 if ch.fade_out else 0), ' '.join(w['disp'] for w in ch.ws)])
    if hook_cue: cues[0][1] = cues[1][0] if len(cues) > 1 else SPEECH_END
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
    if HOOK_ELS:
        print(f'  {min(e.t_in for e in HOOK_ELS):6.2f} -> {max(e.t_out for e in HOOK_ELS):6.2f}  hook: {hook_cue[1]}')
    for e in sorted(ELEMENTS, key=lambda e: e.t_in):
        print(f'  {e.t_in:6.2f} -> {min(e.t_out, END_T):6.2f}  {e.name}')
    print(f'speech ends {SPEECH_END:.2f}s, total {TOTAL / FPS:.2f}s, end card: '
          + (plan['endcard']['name'] if HAS_CARD else 'none'))
    for w_ in WARN: print('WARNING:', w_)


# ================================================================ SFX (a deeper, punchier set than Shreeja's)
SR = 48000
rng = np.random.default_rng(11)


def s_thump():
    n = int(0.22 * SR); t = np.arange(n) / SR
    f = 95 * (45 / 95) ** (t / 0.22); ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t / 0.07)
    click = rng.standard_normal(n) * np.exp(-t / 0.004) * 0.25
    return 0.16 * (body + click)


def s_click():
    n = int(0.035 * SR); t = np.arange(n) / SR
    return 0.05 * (np.sin(2 * np.pi * 3200 * t) * 0.6 + rng.standard_normal(n) * 0.4) * np.exp(-t / 0.006)


def s_tick():
    n = int(0.03 * SR); t = np.arange(n) / SR
    return 0.035 * np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.008)


def s_pop():
    n = int(0.08 * SR); t = np.arange(n) / SR
    f = 900 * (380 / 900) ** (t / 0.08); ph = 2 * np.pi * np.cumsum(f) / SR
    return 0.07 * np.sin(ph) * np.minimum(1, t / 0.002) * np.exp(-t / 0.022)


def noise_sweep(dur, amp, a0, a1):
    n = int(dur * SR); x = rng.standard_normal(n)
    a = np.linspace(a0, a1, n) ** 1.5
    y = np.zeros(n); acc = 0.0
    for i in range(n): acc += a[i] * (x[i] - acc); y[i] = acc
    y = y - 0.5 * np.convolve(y, np.ones(30) / 30, mode='same')
    return y / (np.abs(y).max() + 1e-9), n


def s_swipe():
    y, n = noise_sweep(0.22, 0, 0.05, 0.5)
    return 0.05 * y * np.sin(np.pi * np.linspace(0, 1, n)) ** 2


def s_riser():
    y, n = noise_sweep(0.45, 0, 0.01, 0.6)
    return 0.07 * y * np.linspace(0, 1, n) ** 2


KIND = {'thump': s_thump, 'click': s_click, 'tick': s_tick, 'pop': s_pop, 'swipe': s_swipe, 'riser': s_riser,
        'swish': s_swipe, 'whoosh': s_riser}


def build_audio():
    voice = np.load(f'{WORK}/voice.npy')
    sfx = np.zeros(len(voice), np.float32)
    for t, kind in SFX:
        if not kind: continue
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
        ImageDraw.Draw(th).text((8, 8), f'{t:.2f}s', fill=(255, 255, 0), font=BOLD(26), stroke_width=3,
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
