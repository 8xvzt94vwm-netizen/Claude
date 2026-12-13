#!/usr/bin/env python3
"""Put a corrected transcript onto Whisper's word timings (for Hindi / Hinglish, where Whisper mishears).

  retext.py WORKDIR corrected.txt [--dry]

corrected.txt holds one line per stretch of speech, in SOURCE seconds (as analyze.py printed them):

  11.61 15.66	Did you know, आपकी gut health के लिए फाइबर भी उतना ही important है।
  76.80 82.17	a healthy gut is not about just what you eat, it is about what you feed your gut bacteria.

Whisper's words whose middle falls inside a line's window are replaced by that line's words. Words that match
exactly keep their own timing; the rest are timed by where they sit in the line, spread over the Whisper words
they replace (so a long Whisper word gives its time to a long corrected word). Words outside every window stay.
Write what he SAID, in the script he used (Hindi in Devanagari, English words in Latin), with punctuation: the
subtitles and the sentence breaks come from it. The first run keeps Whisper's version as words_whisper.json.
"""
import argparse, json, shutil, sys

import numpy as np
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import norm_word


def _lin(points, x):
    """Piecewise-linear lookup in [(pos, time), ...] sorted by pos."""
    if x <= points[0][0]: return points[0][1]
    for (p0, t0), (p1, t1) in zip(points, points[1:]):
        if x <= p1: return t0 + (t1 - t0) * ((x - p0) / (p1 - p0) if p1 > p0 else 0)
    return points[-1][1]


def _spread(C, W, t0, t1):
    """Times for corrected words C over the Whisper words W they replace (W may be empty: then [t0, t1])."""
    L = lambda s: max(1, len(norm_word(s)) or len(s))
    if W:
        pts, pos = [], 0
        for w in W:
            pts.append((pos, w['s'])); pos += L(w['text']); pts.append((pos, w['e']))
        total = pos
    else:
        total = 0
        pts = None
    clen = sum(L(c) for c in C) or 1
    out, pos = [], 0
    for c in C:
        a, b = pos / clen, (pos + L(c)) / clen
        pos += L(c)
        if pts: out.append((_lin(pts, a * total), _lin(pts, b * total)))
        else: out.append((t0 + a * (t1 - t0), t0 + b * (t1 - t0)))
    return out


def retime(C, W, win=None):
    """win: (speech start, speech end) of the line's window, for words before the first / after the last match."""
    nW = [norm_word(w['text']) for w in W]
    nC = [norm_word(c) for c in C]
    blocks = [b for b in SequenceMatcher(None, nW, nC, autojunk=False).get_matching_blocks() if b.size]
    times = [None] * len(C)
    anchors = [(-1, -1)]
    for b in blocks:
        for k in range(b.size):
            if nC[b.b + k]:
                times[b.b + k] = (W[b.a + k]['s'], W[b.a + k]['e']); anchors.append((b.b + k, b.a + k))
    anchors.append((len(C), len(W)))
    for (ca, wa), (cb, wb) in zip(anchors, anchors[1:]):
        if cb - ca <= 1: continue
        t0 = W[wa]['e'] if wa >= 0 else (min(win[0], W[0]['s']) if win else W[0]['s'])
        t1 = W[wb]['s'] if wb < len(W) else (max(win[1], W[-1]['e']) if win else W[-1]['e'])
        if wa < 0 and wb == 0 and win: W_ = []                 # words Whisper dropped before its first word
        else: W_ = W[wa + 1:wb]
        if wa < 0 and win and W_: t0 = min(t0, W_[0]['s'])
        for i, t in zip(range(ca + 1, cb), _spread(C[ca + 1:cb], W_, t0, t1)): times[i] = t
    out, last = [], -1.0
    for c, (s, e) in zip(C, times):
        s = max(s, last); e = max(e, s + 0.05)
        out.append(dict(text=c, s=round(s, 3), e=round(e, 3))); last = s
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work'); ap.add_argument('corrected'); ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    wp, bp = Path(a.work) / 'words.json', Path(a.work) / 'words_whisper.json'
    if not bp.exists(): shutil.copy(wp, bp)
    words = json.load(open(bp, encoding='utf-8'))          # always start from Whisper's own words
    db = np.load(Path(a.work) / 'db10ms.npy')
    th = max(-40.0, float(np.percentile(db, 10)) + 10) - 6
    loud = np.nonzero(db >= th)[0] / 100

    def speech(t0, t1):                                   # first and last loud moment inside the window
        x = loud[(loud >= t0) & (loud < t1)]
        return (float(x[0]), float(x[-1]) + 0.01) if len(x) else (t0, t1)
    lines = []
    for ln in open(a.corrected, encoding='utf-8'):
        ln = ln.rstrip('\n')
        if not ln.strip() or ln.lstrip().startswith('#'): continue
        head, text = ln.split('\t', 1) if '\t' in ln else (' '.join(ln.split()[:2]), ' '.join(ln.split()[2:]))
        t0, t1 = (float(x) for x in head.split())
        lines.append((t0, t1, text.split()))
    lines.sort()
    out, used = [], set()
    for t0, t1, C in lines:
        W = [w for w in words if t0 <= (w['s'] + w['e']) / 2 < t1]
        used.update(id(w) for w in W)
        if not W: print(f'warning: no Whisper words in {t0}-{t1}; spread evenly', file=sys.stderr)
        out += retime(C, W, speech(t0, t1)) if W else [dict(text=c, s=round(s, 3), e=round(e, 3))
                                       for c, (s, e) in zip(C, _spread(C, [], t0, t1))]
    out += [w for w in words if id(w) not in used]
    out.sort(key=lambda w: w['s'])
    for t0, t1, C in lines:
        print(f'{t0:6.2f}-{t1:6.2f} ' + ' '.join(f"{w['text']}@{w['s']:.2f}" for w in out if t0 <= w['s'] < t1))
    if not a.dry:
        json.dump(out, open(wp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(f'{len(out)} words -> {wp} (Whisper original kept in {bp.name})')


if __name__ == '__main__':
    main()
