#!/usr/bin/env python3
"""Step 2: plan the re-cut (edit decision list) and per-clip framing, in Meet's own style.

  plan.py WORKDIR --series SLUG|none [--skill-dir DIR] [--burned-in 0.52|none] [--zoom 1.18] [--trim-start S] [--max-clip 5]

- Speech regions come from the loudness envelope; pauses are trimmed to punctuation-aware targets
  (0.22 s after . ? !, 0.14 s after a comma, 0.10 s elsewhere), snapped to frames, split at shot changes.
- Framing (his reels): every clip is a static frame (no push, no drift). A shot opens as filmed (1.0x); the jump
  cuts inside it alternate a gentle 1.12x punch-in centred on his face and the 1.0x frame. Hard cuts only.
- Ending: the series call to action ("Follow the / Daily Habits series.") plays over the end of his last shot for
  the series' cta_seconds. The footage after his last word is used; if the source stops too early the last frame
  is held. Any static end card already in the source is dropped.
- --zoom: reframe every clip this much tighter around his face (punch-ins multiply on top). Use it when he sits
  smaller in the frame than in his reels (face narrower than ~300 px at 1080 wide). base.py crops from the
  full-resolution original, so up to its extra resolution (1440x2560 -> 1.33) nothing is upscaled.
- --shot-frame SHOT:ZOOM[:CX,CY[,FW][:XPOS]]: recompose one shot, e.g. a wide over-the-shoulder opening where he
  is small and the desk runs diagonally: "0:1.55:585,800,170:0.42" punches in to a medium shot on his face at
  (585,800), about 170 px wide, placed 42% across. Use CX,CY(,FW) when the face detector is wrong for that shot
  (hand over his face, false boxes on a painting): the face guard then keeps only detections on that face and
  falls back to that point (widened 1.3x) instead of a false box.
- --trim-start: skip a sigh, a noise or set-up chatter before the real first line (source seconds).
- --max-clip (default 5): a take longer than this with no pause to cut at is split at a word gap (nothing is
  removed), so the 1.0x / punch-in alternation keeps his 2-3 s rhythm through long explanations.
- --burned-in: the source is an already-edited export with captions/illustrations burned in from this fraction of
  the height down (and usually a name tag and gradient). base.py paints them out; see scripts/clean.py.
Writes WORKDIR/plan.json.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import series as series_mod

PUNCH = 1.12          # jump cuts inside a shot alternate 1.0x (as filmed) and this gentle punch-in


def ints(s):
    return [int(x) for x in s.split(',') if x.strip() != '']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work')
    ap.add_argument('--series', required=True, help='series slug, or "none" to keep the source ending')
    ap.add_argument('--skill-dir', default=str(HERE.parent))
    ap.add_argument('--burned-in', default='none')
    ap.add_argument('--zoom', type=float, default=1.0, help='base reframe zoom (1.0 = as filmed)')
    ap.add_argument('--trim-start', type=float, default=0.0, help='ignore everything before this source second')
    ap.add_argument('--max-clip', type=float, default=5.0,
                    help='split a take longer than this (s) at a word gap, so the punch-in rhythm keeps going')
    ap.add_argument('--shot-frame', action='append', default=[],
                    help='SHOT:ZOOM[:CX,CY[:XPOS]] reframe one shot: zoom, his face centre in working-copy px '
                         '(when detection is wrong, e.g. a hand over his face) and where it sits across (0-1)')
    a = ap.parse_args()
    WORK = a.work

    an = json.load(open(f'{WORK}/analysis.json'))
    FPS, SW, SH, NF = an['fps'], an['sw'], an['sh'], an['nframes']
    db = np.load(f'{WORK}/db10ms.npy')
    words = [dict(text=w['text'], s=w['s'], e=w['e']) for w in json.load(open(f'{WORK}/words.json'))]
    faces = json.load(open(f'{WORK}/faces.json'))
    ec_src = an.get('endcard')
    content_end = ec_src['start'] if ec_src else NF
    SCENE_CUTS = [c for c in an['scenes'] if 0 < c < content_end]

    # series call to action (fixed per series)
    cta = None
    if a.series != 'none':
        s = next((x for x in series_mod.load_all(a.skill_dir) if x['slug'] == a.series), None)
        if not s:
            sys.exit(f'unknown series {a.series!r}; run series.py list')
        cta = dict(series=s['slug'], name=s['name'], lines=s['cta'], frames=int(round(s['cta_seconds'] * FPS)))

    # ---------- speech regions (10 ms units)
    floor = float(np.percentile(db, 10))
    TH_ON = max(-40.0, floor + 10); TH_EXT = TH_ON - 10
    on = db > TH_ON
    regs, i, n = [], 0, len(on)
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]: j += 1
            regs.append([i, j]); i = j
        else:
            i += 1
    merged = []
    for r in regs:
        if merged and r[0] - merged[-1][1] < 12: merged[-1][1] = r[1]
        else: merged.append(r)
    merged = [r for r in merged if r[1] - r[0] >= 5]
    for r in merged:  # hysteresis: extend toward soft onsets / tails
        k = 0
        while r[0] > 0 and db[r[0] - 1] > TH_EXT and k < 15: r[0] -= 1; k += 1
        k = 0
        while r[1] < n and db[r[1]] > TH_EXT and k < 20: r[1] += 1; k += 1
    regions = [(x / 100, y / 100) for x, y in merged if x / 100 < content_end / FPS - 0.05]
    if a.trim_start > 0:   # drop sighs / noises / chatter before the real opening line
        regions = [(max(x, a.trim_start), y) for x, y in regions if y > a.trim_start + 0.05]
        words = [w for w in words if w['e'] > a.trim_start + 0.05]
    if not regions:
        sys.exit('no speech found')

    # ---------- snap words into speech regions
    def in_region(t): return any(x <= t <= y for x, y in regions)
    for w in words:
        if not in_region(w['s']):
            nxt = [x for x, y in regions if w['s'] < x < w['e'] + 0.05]
            if nxt: w['s'] = nxt[0]
        if not in_region(w['e']):
            prv = [y for x, y in regions if w['s'] < y < w['e']]
            if prv: w['e'] = prv[-1]

    def punct_before(t):
        prev = [w for w in words if w['s'] < t]
        if not prev or not prev[-1]['text']: return ''
        c = prev[-1]['text'][-1]
        if c in '।॥': c = '.'                   # Hindi / Marathi full stop (danda)
        return c if c in '.,?!' else ''

    # ---------- keep ranges: trim every pause to its target length
    keep, start = [], max(0.0, regions[0][0] - 0.15)   # open on the first word, no dead air
    for k in range(len(regions) - 1):
        e, s2 = regions[k][1], regions[k + 1][0]
        p = punct_before(s2 - 0.01)
        target = 0.22 if p in ('.', '?', '!') else (0.14 if p == ',' else 0.10)
        if s2 - e > target + 0.06:
            keep.append([start, e + target * 0.6])
            start = s2 - target * 0.4
    keep.append([start, regions[-1][1] + 0.16])

    kf = []
    for x, y in keep:
        fa, fb = int(round(x * FPS)), min(int(round(y * FPS)), content_end)
        if fb > fa: kf.append([fa, fb])

    def shot_of(f): return sum(1 for c in SCENE_CUTS if f >= c)

    clips = []
    for fa, fb in kf:
        pts = [fa] + [c for c in SCENE_CUTS if fa < c < fb] + [fb]
        clips += [[x, y] for x, y in zip(pts, pts[1:])]

    def word_overlap(x, y):
        ta, tb = x / FPS, y / FPS
        return max([min(tb, w['e']) - max(ta, w['s']) for w in words] + [0])

    clean = []
    for k, (x, y) in enumerate(clips):  # slivers left by shot changes
        if y - x < 8:
            if word_overlap(x, y) < 0.06:
                continue
            if k + 1 < len(clips) and shot_of(x) == shot_of(clips[k + 1][0]):
                clips[k + 1][0] = x
                continue
        clean.append([x, y])
    clips = clean
    for k, (x, y) in enumerate(clips):  # enter each new shot at most 0.10 s before its first word
        if k > 0 and shot_of(x) != shot_of(clips[k - 1][0]):
            first = [w['s'] for w in words if x / FPS <= w['s'] < y / FPS]
            if first and first[0] - x / FPS > 0.12:
                clips[k][0] = int(round((first[0] - 0.10) * FPS))
    # long takes without a pause: split at the word gap nearest the middle (a comma or full stop wins if close),
    # nothing removed; the alternating punch-in then turns it into a jump cut like the rest of his reel
    k, MAXF = 0, int(a.max_clip * FPS)
    while k < len(clips):
        x, y = clips[k]
        ws = [w for w in words if x / FPS < w['s'] and w['e'] < y / FPS]
        best = None
        for w1, w2 in zip(ws, ws[1:]):
            f = int(round((w1['e'] + w2['s']) / 2 * FPS))
            if y - x <= MAXF or not (x + 1.2 * FPS <= f <= y - 1.2 * FPS): continue
            c = w1['text'][-1:]
            score = abs(f - (x + y) / 2) / (y - x) - (0.3 if c in '.?!।' else 0.15 if c in ',;—' else 0)
            if best is None or score < best[0]: best = (score, f)
        if best:
            clips[k:k + 1] = [[x, best[1]], [best[1], y]]
        else:
            k += 1
    if cta:   # the CTA plays over the end of the last shot: use the footage after his last word if there is any
        clips[-1][1] = min(content_end, clips[-1][1] + cta['frames'])
    else:
        clips[-1][1] = min(content_end, clips[-1][1] + 12)

    # ---------- output timeline
    out, t_out = [], 0
    for x, y in clips:
        out.append(dict(src0=x, src1=y, out0=t_out, out1=t_out + (y - x), shot=shot_of(x)))
        t_out += y - x
    speech_end = int(round(min(t_out, (out[-1]['out0'] + max(0, (regions[-1][1] + 0.16) * FPS - out[-1]['src0'])))))
    if cta:
        need = speech_end + cta['frames'] - t_out
        if need > 0:   # the source stops too soon after his last word: hold the last frame
            last = out[-1]
            out.append(dict(freeze=True, src0=last['src1'] - 1, src1=last['src1'], out0=t_out, out1=t_out + need,
                            shot=last['shot']))
            t_out += need
    total = out[-1]['out1']

    shot_frame = {}
    for spec_ in a.shot_frame:
        p_ = spec_.split(':')
        d_ = dict(zoom=float(p_[1]))
        if len(p_) > 2 and p_[2]:
            v_ = [float(v) for v in p_[2].split(',')]
            d_['fx'], d_['fy'] = v_[:2]
            if len(v_) > 2: d_['fw'] = v_[2]
        if len(p_) > 3 and p_[3]: d_['xpos'] = float(p_[3])
        shot_frame[int(p_[0])] = d_

    # ---------- framing: static, 1.0x at the top of each shot, alternate jump cuts punched in on his face
    mn = 95 * SW / 720
    prev_shot, alt = None, 0
    for c in out:
        new_shot = c['shot'] != prev_shot
        alt = 0 if new_shot else alt + 1
        c['scene_entry'] = new_shot and c['out0'] > 0
        prev_shot = c['shot']
        if c.get('freeze'):
            p_ = out[out.index(c) - 1]
            c.update(zoom=p_['zoom'], fx=p_['fx'], fy=p_['fy'], punch=p_.get('punch', False))
            if 'xpos' in p_: c['xpos'] = p_['xpos']
            if 'face_hint' in p_: c['face_hint'] = p_['face_hint']
            continue
        in_shot = [d for d in faces if shot_of(int(d[0] * FPS)) == c['shot'] and d[3] > mn]
        wmed = float(np.median([d[3] for d in in_shot])) if in_shot else 0
        ok_w = lambda d: 0.6 * wmed <= d[3] <= 1.6 * wmed      # drop false boxes (a painting, a hand)
        dets = [d for d in in_shot if c['src0'] / FPS <= d[0] < c['src1'] / FPS and ok_w(d)]
        if not dets:
            dets = [d for d in in_shot if ok_w(d)]
        c['fx'] = float(np.median([d[1] for d in dets])) if dets else SW / 2
        c['fy'] = float(np.median([d[2] for d in dets])) if dets else SH * 0.30
        c['zoom'] = round(a.zoom * (PUNCH if alt % 2 == 1 else 1.0), 4)
        c['punch'] = alt % 2 == 1
        ov = shot_frame.get(c['shot'])
        if ov:
            c['zoom'] = round(ov['zoom'] * (PUNCH if alt % 2 == 1 else 1.0), 4)
            if 'fx' in ov:
                c['fx'], c['fy'] = ov['fx'], ov['fy']
                c['face_hint'] = [ov['fx'], ov['fy'], ov.get('fw')]   # the face guard trusts this point
            if 'xpos' in ov: c['xpos'] = ov['xpos']

    # ---------- words on the output timeline
    body = [c for c in out if not c.get('freeze')]

    def src2out(t, prefer):
        f = t * FPS
        for c in body:
            if c['src0'] <= f < c['src1']: return (c['out0'] + f - c['src0']) / FPS
        if prefer == 'next':
            nxt = [c for c in body if c['src0'] >= f]
            return nxt[0]['out0'] / FPS if nxt else speech_end / FPS
        prv = [c for c in body if c['src1'] <= f]
        return prv[-1]['out1'] / FPS if prv else 0.0

    ow = []
    for w in words:
        if w['s'] * FPS >= content_end: continue
        s = src2out(w['s'], 'next'); e = src2out(w['e'], 'prev')
        if e <= s: e = s + 0.12
        ow.append(dict(text=w['text'], t0=round(s, 3), t1=round(e, 3)))

    burned = None if a.burned_in in ('none', '', '0') else dict(band=float(a.burned_in))
    plan = dict(fps=FPS, sw=SW, sh=SH, src=an['src'], source=an['source'], total_frames=total, burned_in=burned,
                scenes=an['scenes'], speech_end_frame=speech_end, cta=cta, clips=out, words=ow, zoom=a.zoom,
                thresholds=dict(on=TH_ON, ext=TH_EXT))
    json.dump(plan, open(f'{WORK}/plan.json', 'w'), indent=1)

    print(f'source {content_end / FPS:.2f}s of content -> speech ends {speech_end / FPS:.2f}s'
          + (f", call to action '{cta['name']}' {cta['frames'] / FPS:.2f}s" if cta else '')
          + f' = {total / FPS:.2f}s, {len(out)} clips, speech threshold {TH_ON:.1f} dB')
    for c in out:
        print(f"src {c['src0'] / FPS:6.2f}-{c['src1'] / FPS:6.2f}  out {c['out0'] / FPS:6.2f}-{c['out1'] / FPS:6.2f}"
              f"  shot {c['shot']} zoom {c['zoom']:.2f} face ({c['fx']:.0f},{c['fy']:.0f})"
              f"{' ENTRY' if c['scene_entry'] else ''}{' HOLD' if c.get('freeze') else ''}")


if __name__ == '__main__':
    main()
