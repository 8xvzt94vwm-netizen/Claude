#!/usr/bin/env python3
"""Step 5: Dr Meet Desai's own house style, measured from his reels. Composites the final reel over base.mp4.

  gfx.py WORKDIR SPEC.json OUT.mp4 [--dry] [--preview 1.5,3.2,...] [--srt OUT.srt]

  --dry       resolve the spec, print the blocks, layout and warnings, write the SRT; no rendering
  --preview   render stills WORKDIR/prev_<t>.jpg and a tiled WORKDIR/previews.jpg
Without flags: full render to OUT.mp4 (+ OUT-captions.srt) and a face-guard report.

The look is fixed here on purpose (it is his look); spec.json only says WHAT to show and WHEN
(references/graphics-spec.md). Layers, back to front:
  base.mp4    his natural footage, static frames, hard cuts
  GRADIENT    slate (41,54,58) rising from the bottom: clear above y=1030, solid from y=1580
  TAG         "— Dr Meet Desai" top-left: a coral dash and cream Baskerville, always on
  BLOCKS      one block per idea, always one on screen: headline (cream line + coral line, optional small lead
              line above, coral swash under, coral arcs doodle, cream strike-through), caption (small cream lines
              under 3D illustrations that pop up on the desk), side (illustration left, lines right)
  CTA         the series call to action over the end of his last shot

FACE GUARD (never negotiable): Meet's face is tracked on every output frame (faces.json mapped through
framing.json). Blocks are moved down below the face keep-out zone when they would reach it, and after drawing,
the alpha of the whole overlay is forced to zero inside the keep-out rectangle. Every frame is checked and the
render reports any pixel of graphics inside the face box.
"""
import argparse, functools, json, math, os, re, subprocess, sys, unicodedata, wave
from pathlib import Path
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import Timeline, SpecError, face_track, keepout_boxes

ap = argparse.ArgumentParser()
ap.add_argument('work'); ap.add_argument('spec'); ap.add_argument('out')
ap.add_argument('--dry', action='store_true')
ap.add_argument('--preview', default=None)
ap.add_argument('--srt', default=None)
ARGS = ap.parse_args()
WORK = ARGS.work
SKILL = HERE.parent
FONTS = str(SKILL / 'assets' / 'fonts')
ILLUS = SKILL / 'assets' / 'illus'
SPEC_DIR = Path(ARGS.spec).resolve().parent
SPEC = json.load(open(ARGS.spec))

plan = json.load(open(f'{WORK}/plan.json'))
FR = json.load(open(f'{WORK}/framing.json'))
FRAMING = FR['frames']
faces = json.load(open(f'{WORK}/faces.json'))
scenes = plan.get('scenes') or json.load(open(f'{WORK}/analysis.json'))['scenes']
FPS, TOTAL = plan['fps'], plan['total_frames']
W, H = 1080, 1920
tl = Timeline(plan)
SPEECH_END = tl.speech_end
END_T = TOTAL / FPS
if len(FRAMING) != TOTAL:
    sys.exit('framing.json does not match plan.json - re-run base.py after plan.py')

TRACK = face_track(plan, FRAMING, faces, scenes)          # per frame (cx, cy, w, ok, dx) in output px
KO = keepout_boxes(TRACK, FPS, ax=0.80, up=1.00, down=0.80)

# ================================================================ his house style (do not change per episode)
CREAM = (252, 243, 224)
CORAL = (244, 138, 94)
LINE_C = (242, 152, 114)        # thin coral strokes (swash, arcs) read a touch lighter than the type
TAG_C = (246, 234, 219)
DASH_C = (214, 136, 96)
SLATE = (41, 54, 58)
COLORS = dict(cream=CREAM, coral=CORAL)
TRACKING = 0.05                 # letter-spacing, in em
def OUTLINE(size): return 1.0 if size >= 70 else 0.5   # his type carries a same-colour outline (faux bold)
GRAD_Y0, GRAD_Y1 = 1030, 1580   # gradient: clear above y0, solid below y1 (smoothstep between)

HEAD_BASES = {1: [1369], 2: [1312, 1426], 3: [1255, 1369, 1483]}   # headline baselines by number of lines
HEAD_MAX, HEAD_MIN, HEAD_W = 92, 60, 900                            # size: as large as fits 900 px, max 92
LEAD_SIZE, LEAD_GAP = 44, 132                                       # small lead line above the first big line
SMALL_BASES = {1: [1576], 2: [1532, 1609], 3: [1494, 1571, 1648]}  # caption lines under illustrations
SMALL_ONE, SMALL_TWO, SMALL_W = 58, 54, 860
SIDE_CX, SIDE_W, SIDE_SIZE, SIDE_PITCH, SIDE_MID = 702, 560, 57, 93, 1359
SIDE_ILL = (235, 1450, 290)     # side layout: illustration bottom-centre x, bottom y, height
ILL_BOTTOM = 1480               # illustrations stand on the desk with their bottom here
ILL_H = {1: 320, 2: 280, 3: 240, 4: 230}
TAG_X, TAG_BASE, TAG_SIZE = 116, 196, 30
SAFE_BOTTOM = 1760              # Reels UI: keep everything above this
IN_STAGGER, IN_DUR, IN_RISE = 0.07, 0.17, 24      # lines fade up 24 px in 0.17 s, 0.07 s apart
OUT_DUR, OUT_DROP = 0.10, 10                       # blocks leave fast: 0.1 s fade, 10 px drop
POP_DUR, POP_FADE, POP_FROM = 0.45, 0.15, 0.62     # illustrations pop up from 62% size on the desk
GLIDE = 0.40                                       # the same illustration moving to its next place
STROKE_IN = 0.22                                   # strike-through drawn left to right


@functools.lru_cache(maxsize=None)
def FONT(size): return ImageFont.truetype(f'{FONTS}/libre-baskerville-700-normal.ttf', max(8, int(size)))


# Hindi / Marathi words (e.g. a series name like "रिपोर्टनामा") are set in Noto Serif Devanagari Bold, which matches
# Baskerville Bold's weight. They are shaped as whole runs (conjuncts, reph, matras) and never letter-spaced, since
# tracking would break the headline bar; they share the Latin baseline.
@functools.lru_cache(maxsize=None)
def DFONT(size):
    return ImageFont.truetype(f'{FONTS}/noto-serif-devanagari-700-normal.ttf', max(8, int(size)),
                              layout_engine=ImageFont.Layout.RAQM)


def _is_deva(ch): return '\u0900' <= ch <= '\u097f' or '\ua8e0' <= ch <= '\ua8ff' or ch in '\u200c\u200d'


def runs(text):
    """[(is_devanagari, substring), ...]; spaces stay with the Latin runs."""
    out = []
    for ch in text:
        d = _is_deva(ch)
        if out and out[-1][0] == d: out[-1][1] += ch
        else: out.append([d, ch])
    return [tuple(r) for r in out]


def cl(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_out3(x): x = cl(x); return 1 - (1 - x) ** 3
def e_io(x): x = cl(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def e_back(x, s=1.4): x = cl(x); x -= 1; return x * x * ((s + 1) * x + s) + 1
def lerp(a, b, k): return a + (b - a) * k


WARN, LAYOUT = [], []


# ================================================================ sprites
def ink_width(text, size):
    f, tr, x = FONT(size), TRACKING * size, 0.0
    for deva, r in runs(text):
        x += (DFONT(size).getlength(r) + tr) if deva else (f.getlength(r) + tr * len(r))
    return x - tr


@functools.lru_cache(maxsize=None)
def text_sprite(text, size, color):
    """Tracked Baskerville Bold with his outline and soft drop shadow, drawn at 2x and reduced.
    info: base (pen y), x0 (pen x), w (advance width)."""
    S = 2
    f = FONT(size * S)
    asc, desc = f.getmetrics()
    rs = runs(text)
    if any(d_ for d_, _ in rs):
        da, dd = DFONT(size * S).getmetrics()
        asc, desc = max(asc, da), max(desc, dd)
    tr = TRACKING * size * S
    sw = int(round(OUTLINE(size) * S))
    pad = 24 * S
    tw = ink_width(text, size) * S
    im = Image.new('RGBA', (int(tw) + 2 * pad + size * S // 3, asc + desc + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x, by = float(pad), pad + asc            # pen x, baseline y
    for deva, r in rs:
        if deva:
            fd = DFONT(size * S)
            d.text((x, by), r, font=fd, anchor='ls', fill=color + (255,), stroke_width=sw,
                   stroke_fill=color + (255,))
            x += fd.getlength(r) + tr
            continue
        for i, ch in enumerate(r):           # cumulative advance keeps the font's kerning
            d.text((x + f.getlength(r[:i]) + tr * i, by), ch, font=f, anchor='ls', fill=color + (255,),
                   stroke_width=sw, stroke_fill=color + (255,))
        x += f.getlength(r) + tr * len(r)
    im = im.resize((im.width // S, im.height // S), Image.LANCZOS)
    a = im.split()[3]
    sh = Image.new('RGBA', im.size, (8, 14, 16, 0))
    sh.putalpha(a.point(lambda v: int(v * 0.62)))
    sh = sh.transform(im.size, Image.AFFINE, (1, 0, -2, 0, 1, -4)).filter(ImageFilter.GaussianBlur(5))
    out = Image.alpha_composite(sh, im)
    out.info.update(base=(pad + asc) // S, x0=pad // S, w=tw / S)
    return out


def with_alpha(im, a):
    if a >= 0.999: return im
    arr = np.array(im); arr[..., 3] = (arr[..., 3].astype(np.float32) * max(0.0, a)).astype(np.uint8)
    return Image.fromarray(arr)


def paste(canvas, im, x, y):
    x, y = int(round(x)), int(round(y))
    sx, sy = max(0, -x), max(0, -y)
    if sx >= im.width or sy >= im.height or x >= canvas.width or y >= canvas.height: return
    ex, ey = x + sx, y + sy
    cw, ch = min(im.width - sx, canvas.width - ex), min(im.height - sy, canvas.height - ey)
    if cw <= 0 or ch <= 0: return
    if (sx, sy, cw, ch) != (0, 0, im.width, im.height): im = im.crop((sx, sy, sx + cw, sy + ch))
    canvas.alpha_composite(im, (ex, ey))


def fit_size(lines, maxw, top, low):
    s = top
    while s > low and max(ink_width(t, s) for t in lines) > maxw: s -= 1
    return s


# ================================================================ illustrations (3D, on the desk)
def _emoji_codepoint(e):
    e = e.strip()
    if not e: return None
    if len(e) > 3 and not any(ord(c) > 0x2000 for c in e):          # a Unicode name, e.g. "crescent moon"
        try: e = unicodedata.lookup(e.upper())
        except KeyError: return None
    return '-'.join(f'{ord(c):x}' for c in e if ord(c) not in (0xfe0f,))


def illus_path(item):
    """-> (path, is_his_own). image: a file (absolute, or relative to the spec) or a bundled name;
    name: a bundled name (assets/illus/<name>.png|webp); emoji: a character or its Unicode name."""
    for key in ('image', 'name'):
        v = item.get(key)
        if not v: continue
        for p in (Path(v), SPEC_DIR / v):
            if p.suffix and p.exists(): return p, True
        for ext in ('.png', '.webp'):
            p = ILLUS / f'{v}{ext}'
            if p.exists(): return p, ext == '.png'
    if item.get('emoji'):
        cp = _emoji_codepoint(item['emoji'])
        idx = json.load(open(ILLUS / 'index.json'))
        for name, c in idx.items():
            if c == cp: return ILLUS / f'{name}.webp', False
        cache = Path(os.environ.get('MEETEDIT_CACHE', Path.home() / '.cache' / 'meetedit')) / 'fluent-emoji-3d'
        for cand in (cp, cp + '-fe0f') if cp else ():
            p = cache / 'package' / 'assets' / f'{cand}.webp'
            if p.exists(): return p, False
    return None, False


@functools.lru_cache(maxsize=None)
def illus_sprite(path, own, height):
    """His own art is used as it is; 3D emoji get his muted, clay-like finish. Both get a soft contact shadow."""
    im = Image.open(path).convert('RGBA')
    bb = im.getbbox()
    if bb: im = im.crop(bb)
    w = max(1, int(round(im.width * height / im.height)))
    im = im.resize((w, height), Image.LANCZOS)
    if not own:
        a = np.asarray(im).astype(np.float32)
        rgb = a[..., :3]
        lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
        rgb = lum[..., None] + (rgb - lum[..., None]) * 0.62            # muted colour
        rgb = rgb * 0.90 + np.array([248, 236, 222], np.float32) * 0.10  # warm, chalky
        rgb = 128 + (rgb - 128) * 0.93
        im = Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a[..., 3]]).astype(np.uint8))
    pad = 30
    out = Image.new('RGBA', (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (6, 12, 14, 0)); sh.putalpha(im.split()[3].point(lambda v: int(v * 0.40)))
    out.alpha_composite(sh, (pad, pad + 12))
    out = out.filter(ImageFilter.GaussianBlur(12))
    out.alpha_composite(im, (pad, pad))
    out.info.update(pad=pad)
    return out


# ================================================================ blocks
def norm_lines(raw, first='cream', rest='coral'):
    out = []
    for i, ln in enumerate(raw or []):
        if isinstance(ln, (list, tuple)):
            out.append((str(ln[0]), ln[1] if len(ln) > 1 else (first if i == 0 else rest)))
        else:
            out.append((str(ln), first if i == 0 else rest))
    for t, c in out:
        if c not in COLORS: raise SpecError(f'colour {c!r} (use cream or coral) in line {t!r}')
    return out


class Block:
    def __init__(self, d, idx):
        self.d, self.idx = d, idx
        self.kind = 'side' if d.get('side') else ('caption' if d.get('caption') else 'headline')
        self.t_in = tl.T(d['in'], 'in') if 'in' in d else None
        self.t_out = None if d.get('out') in (None, 'next') else tl.T(d['out'], 'out')
        self.cta = d.get('_cta', False)
        self.dy = 0.0
        self.items = []          # text: dict(spr, x, base, order)
        self.illus = []          # dict(spr, cx, bottom, h, at, id, carry_from, carry_to)
        self.deco = []

    def name(self):
        t = ' / '.join(x[0] for x in (self.lines if hasattr(self, 'lines') else []))
        return t

    def layout(self):
        d = self.d
        order = 0
        if self.kind == 'headline':
            lines = norm_lines(d.get('lines'))
            if not lines: raise SpecError(f'block {self.idx}: needs "lines" (or "caption" / "side")')
            if len(lines) > 3: raise SpecError(f'block {self.idx}: at most 3 headline lines')
            size = d.get('size') or fit_size([t for t, _ in lines], HEAD_W, HEAD_MAX, HEAD_MIN)
            if ink_width(max((t for t, _ in lines), key=len), size) > HEAD_W + 1:
                WARN.append(f'block {self.idx} "{lines[0][0]}": a line is too long even at {size}px; shorten it')
            bases = HEAD_BASES[len(lines)]
            if d.get('lead'):
                lc = norm_lines([d['lead']] if isinstance(d['lead'], str) else [d['lead']], 'cream')
                spr = text_sprite(lc[0][0], LEAD_SIZE, COLORS[lc[0][1]])
                self.items.append(dict(spr=spr, x=540 - spr.info['w'] / 2, base=bases[0] - LEAD_GAP, order=order))
                order += 1
            for (t, c), b in zip(lines, bases):
                spr = text_sprite(t, size, COLORS[c])
                self.items.append(dict(spr=spr, x=540 - spr.info['w'] / 2, base=b, order=order, text=t, size=size))
                order += 1
            self.lines, self.size = lines, size
            last = self.items[-1]
            if d.get('swash'):
                wmax = max(it['spr'].info['w'] for it in self.items if it.get('size'))
                self.deco.append(dict(kind='swash', cx=540, y=last['base'] + 123, half=0.42 * wmax, sag=31,
                                      order=order))
            if d.get('arcs'):
                self.deco.append(dict(kind='arcs', cx=last['x'] + last['spr'].info['w'] - 25, cy=last['base'] + 64,
                                      order=order))
            if d.get('strike'):
                s = d['strike'] if isinstance(d['strike'], dict) else {}
                li = int(s.get('line', len(lines))) - 1
                big = [it for it in self.items if it.get('size')]
                if not 0 <= li < len(big): raise SpecError(f'block {self.idx}: strike line {li + 1} does not exist')
                it = big[li]
                txt = it['text'].rstrip('.,!?;:…')
                x_end = it['x'] + ink_width(txt, it['size']) if txt else it['x'] + it['spr'].info['w']
                at = tl.T(s['at'], 'at') if s.get('at') else None
                self.deco.append(dict(kind='strike', x0=it['x'] + 0.04 * it['size'], x1=x_end,
                                      y=it['base'] - 0.37 * it['size'], at=at, order=order))
        elif self.kind == 'caption':
            lines = norm_lines(d['caption'], 'cream', 'cream')
            if len(lines) > 3: raise SpecError(f'block {self.idx}: at most 3 caption lines')
            size = d.get('size') or fit_size([t for t, _ in lines], SMALL_W, SMALL_ONE if len(lines) == 1
                                             else SMALL_TWO, 40)
            for (t, c), b in zip(lines, SMALL_BASES[len(lines)]):
                spr = text_sprite(t, size, COLORS[c])
                self.items.append(dict(spr=spr, x=540 - spr.info['w'] / 2, base=b, order=order, text=t, size=size))
                order += 1
            self.lines, self.size = lines, size
            ill = d.get('illus') or []
            n = max(1, len(ill))
            hdef = ILL_H.get(n, 220)
            sprs = []
            for j, it in enumerate(ill):
                p, own = illus_path(it)
                if p is None:
                    WARN.append(f'block {self.idx}: illustration {it} not found (bundled names: assets/illus; or '
                                f'run setup.sh for every emoji)')
                    continue
                h = int(it.get('size', hdef))
                sprs.append((it, illus_sprite(str(p), own, h), h))
            total_w = sum(s.width - 2 * s.info['pad'] for _, s, _ in sprs) * 0.92
            x = 540 - total_w / 2
            for j, (it, s, h) in enumerate(sprs):
                w_ = (s.width - 2 * s.info['pad'])
                at = tl.T(it['at'], 'at') if it.get('at') else None
                self.illus.append(dict(spr=s, cx=x + w_ * 0.46, bottom=ILL_BOTTOM + it.get('dy', 0), h=h, at=at,
                                       id=it.get('id'), j=j))
                x += w_ * 0.92
        else:  # side
            lines = norm_lines(d['side'])
            if len(lines) > 4: raise SpecError(f'block {self.idx}: at most 4 side lines')
            size = d.get('size') or fit_size([t for t, _ in lines], SIDE_W, SIDE_SIZE, 40)
            n = len(lines)
            for i, (t, c) in enumerate(lines):
                b = SIDE_MID + (i - (n - 1) / 2) * SIDE_PITCH
                spr = text_sprite(t, size, COLORS[c])
                self.items.append(dict(spr=spr, x=SIDE_CX - spr.info['w'] / 2, base=b, order=i, text=t, size=size))
            self.lines, self.size = lines, size
            for it in (d.get('illus') or [])[:1]:
                p, own = illus_path(it)
                if p is None:
                    WARN.append(f'block {self.idx}: illustration {it} not found'); continue
                h = int(it.get('size', SIDE_ILL[2]))
                at = tl.T(it['at'], 'at') if it.get('at') else None
                self.illus.append(dict(spr=illus_sprite(str(p), own, h), cx=SIDE_ILL[0], bottom=SIDE_ILL[1], h=h,
                                       at=at, id=it.get('id'), j=0))

    def extent(self):
        tops, bots = [], []
        for it in self.items:
            s = it['spr']
            tops.append(it['base'] - s.info['base'] + 20); bots.append(it['base'] - s.info['base'] + s.height - 20)
        for il in self.illus:
            tops.append(il['bottom'] - il['h']); bots.append(il['bottom'])
        for dc in self.deco:
            if dc['kind'] == 'swash': bots.append(dc['y'] + 4)
            if dc['kind'] == 'arcs': tops.append(dc['cy'] - 135); bots.append(dc['cy'] + 135)
        return min(tops), max(bots)


def build_blocks():
    raw = SPEC.get('blocks')
    if not raw: raise SpecError('spec needs "blocks" (see references/graphics-spec.md)')
    blocks = [Block(d, i + 1) for i, d in enumerate(raw)]
    cta = plan.get('cta')
    last_word = tl.words[-1]['t1'] if tl.words else SPEECH_END
    if cta:
        b = Block(dict(lines=cta['lines'], _cta=True), len(blocks) + 1)
        b.t_in = last_word - 0.03
        b.cta = True
        blocks.append(b)
    for b in blocks:
        if b.t_in is None: raise SpecError(f'block {b.idx}: needs "in"')
        b.layout()
    blocks.sort(key=lambda b: b.t_in)
    for i, b in enumerate(blocks):                   # one block at a time: each leaves as the next arrives
        nxt = blocks[i + 1].t_in if i + 1 < len(blocks) else None
        if b.t_out is None:
            b.t_out = (nxt - 0.10) if nxt is not None else (END_T + 1 if b.cta else SPEECH_END)
        if nxt is not None and b.t_out > nxt - 0.05:
            if b.d.get('out') not in (None, 'next'):
                WARN.append(f'block {b.idx} ends at {b.t_out:.2f}s after the next one starts ({nxt:.2f}s); '
                            f'trimmed')
            b.t_out = nxt - 0.10
        if b.t_out - b.t_in < 0.6 and not b.cta:
            WARN.append(f'block {b.idx} "{b.lines[0][0]}" is on screen only {b.t_out - b.t_in:.2f}s')
        for il in b.illus:
            if il['at'] is None: il['at'] = b.t_in + 0.06 + 0.12 * il['j']
    # the same illustration id in back-to-back blocks glides to its new place instead of popping again
    for a, b in zip(blocks, blocks[1:]):
        for il in b.illus:
            if not il['id']: continue
            prev = next((p for p in a.illus if p['id'] == il['id']), None)
            if prev:
                prev['carry_to'] = True
                il['carry_from'] = (prev['cx'], prev['bottom'] + a.dy, prev['h'], prev['spr'])
    # face guard, layout: move a block down below the face keep-out zone if it would reach it
    for b in blocks:
        k0, k1 = int(b.t_in * FPS), min(TOTAL, int((b.t_out + OUT_DUR) * FPS) + 1)
        kb = [KO[k][3] for k in range(max(0, k0), k1) if KO[k] is not None]
        top, bot = b.extent()
        if kb and max(kb) + 16 > top:
            need = max(kb) + 16 - top
            room = max(0, SAFE_BOTTOM - bot)
            b.dy = min(need, room)
            msg = f'block {b.idx}: moved down {b.dy:.0f}px to stay below Meet\'s face'
            if need > room: msg += f' (still {need - room:.0f}px short: the guard erases what remains)'
            LAYOUT.append(msg)
    return blocks


try:
    BLOCKS = build_blocks()
except SpecError as e:
    sys.exit(f'spec error: {e}')


# ================================================================ drawing
def draw_swash(cv, dc, dy, prog, alpha):
    """A smile-shaped coral swash, thin at both ends and about 4.5 px in the middle, drawn on from the left."""
    if prog <= 0 or alpha <= 0: return
    S = 4
    x0, x1, y = dc['cx'] - dc['half'], dc['cx'] + dc['half'], dc['y'] + dy
    X0, Y0 = int(x0 - 12), int(y - dc['sag'] - 16)
    w_, h_ = int(x1 - x0 + 24), int(dc['sag'] * 2 + 40)
    im = Image.new('L', (w_ * S, h_ * S), 0); d = ImageDraw.Draw(im)
    n = 240
    pts = []
    for i in range(int(n * prog) + 1):
        u = i / n
        x = x0 + (x1 - x0) * u
        yy = y - dc['sag'] + dc['sag'] * (1 - (2 * u - 1) ** 2) - 6 * max(0, abs(2 * u - 1) - 0.9) / 0.1
        pts.append(((x - X0) * S, (yy - Y0) * S, (0.7 + 1.6 * math.sin(math.pi * u) ** 0.6) * S))
    for (ax, ay, ar), (bx, by, br) in zip(pts, pts[1:]):
        r = (ar + br) / 2
        d.line((ax, ay, bx, by), fill=255, width=max(1, int(round(2 * r))))
        d.ellipse((bx - r, by - r, bx + r, by + r), fill=255)
    m = im.resize((w_, h_), Image.LANCZOS).point(lambda v: int(v * alpha))
    lay = Image.new('RGBA', (w_, h_), LINE_C + (0,)); lay.putalpha(m)
    paste(cv, lay, X0, Y0)


ARCS = ((73, 190, 420), (103, 170, 460), (133, 120, 390))     # radius, start, end (degrees, clockwise from east)


def draw_arcs(cv, dc, dy, t_rel, alpha):
    S = 3
    R = 140
    cx, cy = dc['cx'], dc['cy'] + dy
    im = Image.new('L', (2 * R * S, 2 * R * S), 0); d = ImageDraw.Draw(im)
    for i, (r, a0, a1) in enumerate(ARCS):
        p = e_out3((t_rel - 0.06 * i) / 0.40)
        if p <= 0: continue
        d.arc((R * S - r * S, R * S - r * S, R * S + r * S, R * S + r * S), a0, a0 + (a1 - a0) * p, fill=255,
              width=int(2.6 * S))
    m = im.resize((2 * R, 2 * R), Image.LANCZOS).point(lambda v: int(v * alpha))
    lay = Image.new('RGBA', (2 * R, 2 * R), LINE_C + (0,)); lay.putalpha(m)
    paste(cv, lay, cx - R, cy - R)


def draw_strike(cv, dc, dy, prog, alpha):
    if prog <= 0: return
    x0, x1, y = dc['x0'], dc['x0'] + (dc['x1'] - dc['x0']) * prog, dc['y'] + dy
    lay = Image.new('RGBA', (int(x1 - x0) + 8, 14), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle((2, 5, int(x1 - x0) + 2, 9), fill=CREAM + (int(255 * alpha),))
    sh = lay.filter(ImageFilter.GaussianBlur(2))
    paste(cv, sh, x0 - 1, y - 5 + 2)
    paste(cv, lay, x0 - 2, y - 7)


def draw_illus(cv, il, b, t, out_a, out_dy):
    if t < il['at']: return
    if il.get('carry_from') and t < b.t_in + GLIDE:
        u = e_io((t - b.t_in) / GLIDE)
        pcx, pb, ph, pspr = il['carry_from']
        cx, bot, h = lerp(pcx, il['cx'], u), lerp(pb, il['bottom'] + b.dy, u), lerp(ph, il['h'], u)
        spr = il['spr'] if u > 0.5 else pspr
        sc, a = h / (spr.height - 2 * spr.info['pad']), 1.0
    else:
        u = (t - il['at']) / POP_DUR
        sc = 1.0 if il.get('carry_from') else lerp(POP_FROM, 1.0, e_back(u))
        a = 1.0 if il.get('carry_from') else cl((t - il['at']) / POP_FADE)
        cx, bot, spr = il['cx'], il['bottom'] + b.dy, il['spr']
    a *= out_a
    if a <= 0.004: return
    if abs(sc - 1) > 0.004:
        spr = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BILINEAR)
        pad = spr.info.get('pad', il['spr'].info['pad']) * sc
    else:
        pad = spr.info['pad']
    paste(cv, with_alpha(spr, a), cx - spr.width / 2, bot + out_dy - spr.height + pad)


def draw_block(cv, b, t):
    if t < b.t_in or t >= b.t_out + OUT_DUR: return
    leaving = t >= b.t_out
    out_a = 1.0 - cl((t - b.t_out) / OUT_DUR) if leaving else 1.0
    out_dy = OUT_DROP * e_out3((t - b.t_out) / OUT_DUR) if leaving else 0.0
    for il in b.illus:
        if leaving and il.get('carry_to'):
            draw_illus(cv, il, b, t, 1.0, 0.0)      # it stays and glides into the next block
        else:
            draw_illus(cv, il, b, t, out_a, out_dy)
    for it in b.items:
        u = (t - b.t_in - IN_STAGGER * it['order']) / IN_DUR
        if u <= 0: continue
        a = cl(u) * out_a
        rise = IN_RISE * (1 - e_out3(u))
        s = it['spr']
        paste(cv, with_alpha(s, a), it['x'] - s.info['x0'], it['base'] + b.dy + rise + out_dy - s.info['base'])
    for dc in b.deco:
        t0 = b.t_in + IN_STAGGER * dc['order']
        if dc['kind'] == 'swash':
            draw_swash(cv, dc, b.dy + out_dy, e_out3((t - t0) / 0.30), cl((t - t0) / 0.10) * out_a)
        elif dc['kind'] == 'arcs':
            draw_arcs(cv, dc, b.dy + out_dy, t - t0, cl((t - t0) / 0.12) * out_a)
        elif dc['kind'] == 'strike':
            at = dc['at'] if dc['at'] is not None else b.t_in + 0.35
            draw_strike(cv, dc, b.dy + out_dy, e_out3((t - at) / STROKE_IN), out_a)


def tag_sprite():
    spr = text_sprite('Dr Meet Desai', TAG_SIZE, TAG_C)
    w_ = int(TAG_X + spr.info['w'] + 30)
    cv = Image.new('RGBA', (w_, 240), (0, 0, 0, 0))
    paste(cv, spr, TAG_X - spr.info['x0'], TAG_BASE - spr.info['base'])
    dash = Image.new('RGBA', (40, 12), (0, 0, 0, 0))
    ImageDraw.Draw(dash).rectangle((2, 4, 37, 6), fill=DASH_C + (255,))
    shd = Image.new('RGBA', (40, 12), (8, 14, 16, 0)); shd.putalpha(dash.split()[3].point(lambda v: int(v * 0.5)))
    paste(cv, shd.filter(ImageFilter.GaussianBlur(2)), 63, 180)
    paste(cv, dash, 62, 177)
    return cv


TAG = tag_sprite()
TAG_BOX = (50, 160, TAG.width, 210)

# gradient (skipped when the source is one of his edited exports, which already carries it)
BAKED = bool(FR.get('gradient_baked'))
_gy = np.arange(GRAD_Y0, H, dtype=np.float32)
_u = np.clip((_gy - GRAD_Y0) / (GRAD_Y1 - GRAD_Y0), 0, 1)
GRAD_A = (_u * _u * (3 - 2 * _u))[:, None, None]
GRAD_C = np.array(SLATE, np.float32)[None, None, :]


# ================================================================ face guard
def ko_mask_apply(arr, k, feather=28):
    """Zero the overlay's alpha inside the keep-out rectangle (feathered just outside it)."""
    b = KO[k]
    if b is None: return
    x0, y0, x1, y1 = b
    X0, Y0 = int(max(0, x0 - feather)), int(max(0, y0 - feather))
    X1, Y1 = int(min(W, x1 + feather + 1)), int(min(H, y1 + feather + 1))
    if X1 <= X0 or Y1 <= Y0: return
    xs = np.arange(X0, X1, dtype=np.float32); ys = np.arange(Y0, Y1, dtype=np.float32)
    dx = np.maximum(np.maximum(x0 - xs, 0), xs - x1)[None, :]
    dy = np.maximum(np.maximum(y0 - ys, 0), ys - y1)[:, None]
    m = np.clip(np.sqrt(dx * dx + dy * dy) / feather, 0, 1)
    arr[Y0:Y1, X0:X1, 3] = (arr[Y0:Y1, X0:X1, 3].astype(np.float32) * m).astype(np.uint8)


def face_box(k):
    cx, cy, w = TRACK[k][:3]
    return (int(max(0, cx - 0.5 * w)), int(max(0, cy - 0.5 * w)), int(min(W, cx + 0.5 * w + 1)),
            int(min(H, cy + 0.5 * w + 1)))


def head_box(k, m=30):
    """His head with hair, plus a margin: what the name tag must never touch."""
    if TRACK[k] is None: return None
    cx, cy, w = TRACK[k][:3]
    return (cx - 0.62 * w - m, cy - 0.80 * w - m, cx + 0.62 * w + m, cy + 0.65 * w + m)


def tag_alpha(k):
    """The name tag is always on, except that it fades out if his head ever comes near it."""
    a = 1.0
    for j in range(max(0, k - 4), min(TOTAL, k + 5)):
        b = head_box(j)
        if b and b[0] < TAG_BOX[2] and b[2] > TAG_BOX[0] and b[1] < TAG_BOX[3] and b[3] > TAG_BOX[1]:
            a = min(a, abs(j - k) / 5)
    return a


GUARD = dict(checked=0, hits=0, fallback=0)


def compose(k, base_rgb):
    t = (k + 0.5) / FPS
    out = base_rgb.astype(np.float32)
    if not BAKED:                                   # gradient, kept off the face too
        g = GRAD_A.copy()
        b = KO[k]
        if b is not None and b[3] > GRAD_Y0:
            ga = np.ones((H - GRAD_Y0, W), np.float32)
            x0, y0, x1, y1 = b
            sub = np.zeros((H, W, 4), np.uint8); sub[..., 3] = 255
            ko_mask_apply(sub, k)
            ga *= sub[GRAD_Y0:, :, 3].astype(np.float32) / 255
            g = g * ga[..., None]
        out[GRAD_Y0:] = out[GRAD_Y0:] * (1 - g) + GRAD_C * g
    cv = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for b in BLOCKS:
        draw_block(cv, b, t)
    arr = np.array(cv)
    ko_mask_apply(arr, k)
    ta = tag_alpha(k)                               # the tag has its own, tighter guard (see head_box)
    if ta > 0:
        tg = np.array(with_alpha(TAG, ta))
        th, tw_ = tg.shape[:2]
        sub = arr[:th, :tw_].astype(np.float32); ta_ = tg[..., 3:4].astype(np.float32) / 255
        sa = sub[..., 3:4] / 255
        oa = ta_ + sa * (1 - ta_)
        rgb = (tg[..., :3] * ta_ + sub[..., :3] * sa * (1 - ta_)) / np.maximum(oa, 1e-6)
        arr[:th, :tw_] = np.dstack([rgb, oa * 255]).clip(0, 255).astype(np.uint8)
    if TRACK[k] is not None:
        GUARD['checked'] += 1
        if not TRACK[k][3]: GUARD['fallback'] += 1
        x0, y0, x1, y1 = face_box(k)
        if arr[y0:y1, x0:x1, 3].max(initial=0) > 0: GUARD['hits'] += 1
    a = arr[..., 3:4].astype(np.float32) / 255
    out = out * (1 - a) + arr[..., :3].astype(np.float32) * a
    return np.clip(out, 0, 255).astype(np.uint8)


# ================================================================ SRT (spoken words, for the post's captions)
def ts(x):
    x = max(0.0, x); h_ = int(x // 3600); m_ = int(x % 3600 // 60); s_ = x % 60
    return f'{h_:02d}:{m_:02d}:{int(s_):02d},{int(round((s_ - int(s_)) * 1000)):03d}'


FIXES = {str(k).lower(): str(v) for k, v in (SPEC.get('fixes') or {}).items()}   # mis-heard words, SRT only


def _fixed(t):
    core = t.strip('.,!?;:…"\'')
    rep = FIXES.get(core.lower())
    return t.replace(core, rep, 1) if rep and core else t


AUX = {'है', 'हैं', 'हूँ', 'हूं', 'हो', 'था', 'थे', 'थी', 'थीं', 'ना', 'ना,', 'है।', 'हैं।', 'हूँ।', 'है?', 'हैं?'}


def write_srt(path, width=36):
    """Sentence cues; a long sentence is split into near-equal parts at the best word gaps: after a comma if one
    is near, never leaving a Hindi auxiliary (है, हैं, हूँ ...) to open the next cue, never a one-word cue."""
    sents, cur = [], []
    for w in tl.words:
        cur.append(dict(w, text=_fixed(w['text'])))
        if cur[-1]['text'][-1:] in '.?!।':
            sents.append(cur); cur = []
    if cur: sents.append(cur)
    cues = []
    for s_ in sents:
        L = [len(x['text']) + 1 for x in s_]
        total = sum(L)
        n = min(-(-total // width), max(1, len(s_) // 2))
        pos = np.cumsum(L)                       # characters up to and including word i
        cuts, last = [], -1
        for k in range(1, n):
            best = None
            for i in range(last + 2, len(s_) - 2):   # cut after word i; at least two words on each side
                sc = abs(pos[i] - k * total / n)
                if s_[i]['text'][-1:] in ',;—': sc -= 12
                if s_[i + 1]['text'] in AUX: sc += 40
                if best is None or sc < best[0]: best = (sc, i)
            if best is None: break
            cuts.append(best[1]); last = best[1]
        a = 0
        for c in cuts + [len(s_) - 1]:
            cues.append(s_[a:c + 1]); a = c + 1
    lines = []
    for i, c in enumerate(cues):
        t0, t1 = c[0]['t0'], c[-1]['t1']
        if i + 1 < len(cues): t1 = min(t1, cues[i + 1][0]['t0'])      # never overlap the next cue
        lines.append(f"{i + 1}\n{ts(t0)} --> {ts(max(t1, t0 + 0.3))}\n{' '.join(x['text'] for x in c)}\n")
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))


srt_path = ARGS.srt or re.sub(r'\.mp4$', '', ARGS.out) + '-captions.srt'


def report():
    print('blocks (in -> out, seconds):')
    for b in BLOCKS:
        lines = ' / '.join(t for t, _ in b.lines)
        extra = []
        if b.d.get('lead'): extra.append('lead "' + (b.d['lead'] if isinstance(b.d['lead'], str) else b.d['lead'][0]) + '"')
        extra += [dc['kind'] for dc in b.deco]
        if b.illus: extra.append('illus ' + ', '.join((il['id'] or '') + f"@{il['at']:.2f}" for il in b.illus))
        kind = 'CTA' if b.cta else b.kind
        print(f'  {b.t_in:6.2f} -> {min(b.t_out, END_T):6.2f}  {kind:8s} {b.size}px  "{lines}"'
              + (f"  [{'; '.join(extra)}]" if extra else ''))
    for l_ in LAYOUT: print('  ' + l_)
    fb = sum(1 for k in range(TOTAL) if TRACK[k] and not TRACK[k][3])
    kb = [b[3] for b in KO if b]
    print(f'face track: {TOTAL} frames, {fb} on widened fallback boxes; keep-out zone ends between '
          f'y={min(kb):.0f} and y={max(kb):.0f}')
    print(f"gradient: {'already in the source picture' if BAKED else 'drawn'}; speech ends {SPEECH_END:.2f}s, "
          f"total {END_T:.2f}s, ending: " + (' / '.join(t for t, _ in plan['cta']['lines']) if plan.get('cta')
                                             else 'none'))
    for w_ in WARN: print('WARNING:', w_)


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
        im = Image.fromarray(compose(k, read_frame(k)))
        im.save(f'{WORK}/prev_{t:06.2f}.jpg', quality=88)
        th = im.resize((270, 480), Image.LANCZOS)
        ImageDraw.Draw(th).text((8, 8), f'{t:.2f}s', fill=(255, 255, 0), font=FONT(22), stroke_width=3,
                                stroke_fill=(0, 0, 0))
        tiles.append(th)
    if tiles:
        cols = min(6, len(tiles)); rows = math.ceil(len(tiles) / cols)
        sheet = Image.new('RGB', (cols * 270, rows * 480), (0, 0, 0))
        for i, th in enumerate(tiles): sheet.paste(th, ((i % cols) * 270, (i // cols) * 480))
        sheet.save(f'{WORK}/previews.jpg', quality=85)
        print('previews ->', f'{WORK}/previews.jpg')
    print(f"face guard on previews: {GUARD['hits']} frame(s) with graphics in the face box")
    sys.exit(0)

# ================================================================ audio: his voice only (his reels carry no music or effects)
SR = 48000
voice = np.load(f'{WORK}/voice.npy')
need = int(round(END_T * SR))
if len(voice) < need: voice = np.vstack([voice, np.zeros((need - len(voice), 2), np.float32)])
pcm = (np.clip(voice[:need], -1, 1) * 32767).astype(np.int16)
with wave.open(f'{WORK}/mix.wav', 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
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
    enc.stdin.write(np.ascontiguousarray(compose(k, np.frombuffer(buf, np.uint8).reshape(H, W, 3))).tobytes())
    if k % 150 == 0: print('gfx frame', k, '/', TOTAL, flush=True)
enc.stdin.close(); enc.wait(); dec.kill()
g = GUARD
print(f"FACE GUARD: {g['checked']} frames checked, {g['hits']} with graphics inside the face box "
      f"({g['fallback']} frames used a widened fallback face box)")
print('FACE GUARD', 'PASSED' if g['hits'] == 0 else 'FAILED')
print('done', ARGS.out)
