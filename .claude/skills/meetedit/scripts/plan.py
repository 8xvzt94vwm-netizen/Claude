#!/usr/bin/env python3
"""Step 2: plan the snappy re-cut (edit decision list) and per-clip framing.

  plan.py WORKDIR --series SLUG|none [--skill-dir DIR] [--wide-shots auto|""|0,2] [--wide-entry 1,3]
          [--burned-in 0.58|none]

- Speech regions come from the loudness envelope; pauses are trimmed to punctuation-aware targets
  (0.22 s after . ? !, 0.14 s after a comma, 0.10 s elsewhere), snapped to frames, split at shot changes.
- Any static, silent end card already in the source is dropped and the series end card is appended,
  held for the series' hold_seconds, so every episode of a series ends on the identical image.
- Framing (Meet): faces are centred; jump cuts alternate a 1.06x "wide" and a 1.18x "close" frame, each with a slow
  2.5% push and a sideways drift whose direction alternates. base.py reframes clips under depth titles to 1.0x.
- --burned-in: the source already has burned-in captions/graphics from this fraction of the height down (an
  already-edited export). gfx.py then lays an opaque page over that band and base.py paints out static overlays
  such as a corner name tag. Use "none" (default) for raw camera footage.
  --wide-shots: shots kept un-cropped (1.0x), "auto" = the opening shot if it is shorter than 4 s.
  --wide-entry: shots whose FIRST clip stays wide (e.g. a shot where something is handed into frame).
Writes WORKDIR/plan.json.
"""
import argparse, json, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import series as series_mod

BASE, PUNCH = 1.06, 1.18


def ints(s):
    return [int(x) for x in s.split(',') if x.strip() != '']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work')
    ap.add_argument('--series', required=True, help='series slug, or "none" to keep the source ending')
    ap.add_argument('--skill-dir', default=str(HERE.parent))
    ap.add_argument('--wide-shots', default='auto')
    ap.add_argument('--wide-entry', default='')
    ap.add_argument('--burned-in', default='none')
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

    # end card to append
    endcard = None
    if a.series != 'none':
        s = next((x for x in series_mod.load_all(a.skill_dir) if x['slug'] == a.series), None)
        if not s:
            sys.exit(f'unknown series {a.series!r}; run series.py list')
        endcard = dict(path=s['endcard_path'], frames=int(round(s['hold_seconds'] * FPS)), series=s['slug'],
                       name=s['name'])
    elif ec_src:
        endcard = dict(path=ec_src['image'], frames=ec_src['end'] - ec_src['start'] + 21, series=None,
                       name='(source end card)')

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
    tail_room = content_end - (6 if ec_src else 0)
    clips[-1][1] = min(tail_room, clips[-1][1] + (6 if endcard else 12))

    # ---------- output timeline
    out, t_out = [], 0
    for x, y in clips:
        out.append(dict(src0=x, src1=y, out0=t_out, out1=t_out + (y - x), shot=shot_of(x)))
        t_out += y - x
    speech_end = t_out
    if endcard:
        out.append(dict(endcard=True, src0=None, src1=None, out0=t_out, out1=t_out + endcard['frames'],
                        shot=len(SCENE_CUTS) + 1))
    total = out[-1]['out1']

    # ---------- framing
    if a.wide_shots == 'auto':
        first_len = (SCENE_CUTS[0] if SCENE_CUTS else content_end) / FPS
        wide = [0] if SCENE_CUTS and first_len < 4.0 else []
    else:
        wide = ints(a.wide_shots)
    wide_entry = ints(a.wide_entry)
    mn = 95 * SW / 720
    prev_shot, alt = None, 0
    for c in out:
        new_shot = c['shot'] != prev_shot
        alt = 0 if new_shot else alt + 1
        c['scene_entry'] = new_shot and c['out0'] > 0
        c['drift'] = 1 if alt % 2 == 0 else -1
        prev_shot = c['shot']
        if c.get('endcard'):
            c.update(zoom=1.0, push=0.035, fx=SW / 2, fy=SH * 0.406, drift=0)
            continue
        if c['shot'] in wide:
            c.update(zoom=1.0, push=0.03, fx=SW / 2, fy=SH * 0.406)
            continue
        dets = [d for d in faces if c['src0'] / FPS <= d[0] < c['src1'] / FPS and d[3] > mn]
        if not dets:
            dets = [d for d in faces if shot_of(int(d[0] * FPS)) == c['shot'] and d[3] > mn]
        c['fx'] = float(np.median([d[1] for d in dets])) if dets else SW / 2
        c['fy'] = float(np.median([d[2] for d in dets])) if dets else SH * 0.4375
        if c['shot'] in wide_entry and alt == 0:
            c.update(zoom=1.0, push=0.05)
        else:
            c.update(zoom=BASE if alt % 2 == 0 else PUNCH, push=0.025)

    # ---------- words on the output timeline
    body = out[:-1] if endcard else out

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

    burned = None if a.burned_in in ('none', '', '0') else dict(lower=float(a.burned_in))
    plan = dict(fps=FPS, sw=SW, sh=SH, src=an['src'], source=an['source'], total_frames=total, burned_in=burned,
                scenes=an['scenes'],
                speech_end_frame=speech_end, endcard=endcard, clips=out, words=ow,
                thresholds=dict(on=TH_ON, ext=TH_EXT))
    json.dump(plan, open(f'{WORK}/plan.json', 'w'), indent=1)

    print(f'source {content_end / FPS:.2f}s of content -> {speech_end / FPS:.2f}s edited'
          + (f" + {endcard['frames'] / FPS:.2f}s end card ({endcard['name']})" if endcard else '')
          + f' = {total / FPS:.2f}s, {len(out)} clips, speech threshold {TH_ON:.1f} dB')
    for c in out:
        if c.get('endcard'):
            print(f"END CARD out {c['out0'] / FPS:6.2f}-{c['out1'] / FPS:6.2f}  {endcard['path']}")
        else:
            print(f"src {c['src0'] / FPS:6.2f}-{c['src1'] / FPS:6.2f}  out {c['out0'] / FPS:6.2f}-{c['out1'] / FPS:6.2f}"
                  f"  shot {c['shot']} zoom {c['zoom']:.2f} face ({c['fx']:.0f},{c['fy']:.0f})"
                  f"{' ENTRY' if c['scene_entry'] else ''}")


if __name__ == '__main__':
    main()
