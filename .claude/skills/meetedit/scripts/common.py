"""Helpers shared by the pipeline scripts: word matching, time references, and the per-frame face track."""
import difflib, json, re
import numpy as np


def norm_word(s):
    """How words are matched in spec.json: lowercase, letters/digits/hyphens only ("Doctor," -> "doctor").
    Devanagari words (Hindi / Marathi transcripts) are kept as written, without the danda."""
    s = re.sub(r'[^a-z0-9\-\u0900-\u097f]', '', s.lower().replace('’', "'").replace("'", ''))
    return s.replace('\u0964', '').replace('\u0965', '')


def merge_words(ws, t0='t0', t1='t1'):
    """Whisper sometimes splits hyphenated words ("well", "-being"); glue them back together."""
    out = []
    for w in ws:
        if w['text'].startswith('-') and out:
            out[-1]['text'] += w['text']; out[-1][t1] = w[t1]
        else:
            out.append(dict(w))
    return out


class SpecError(Exception):
    pass


class Timeline:
    """Resolves spec time references against plan.json (output timeline).

    A reference is a number (seconds), "end", {"word": "...", "occ": 0, "edge": "start|end", "offset": s},
    {"shot": n, "offset": s}, {"t": s}, or {"min": [...]} / {"max": [...]}.
    """
    DEF_OFF = {'in': -0.06, 'out': 0.10, 'at': 0.0}

    def __init__(self, plan):
        self.plan = plan
        self.fps = plan['fps']
        self.speech_end = plan['speech_end_frame'] / self.fps
        self.words = merge_words(plan['words'])
        for w in self.words:
            w['n'] = norm_word(w['text'])
        self.shot_starts = {}
        for c in plan['clips']:
            if not c.get('endcard'):
                self.shot_starts.setdefault(c['shot'], c['out0'] / self.fps)

    def shot_start(self, n):
        later = [t for s, t in self.shot_starts.items() if s >= n]
        if not later:
            raise SpecError(f'shot {n} is not in the edit (shots: {sorted(self.shot_starts)})')
        return self.shot_starts[n] if n in self.shot_starts else min(later)

    def find(self, phrase, occ=0):
        toks = [norm_word(x) for x in str(phrase).split()]
        ws = self.words
        hits = [i for i in range(len(ws) - len(toks) + 1) if [w['n'] for w in ws[i:i + len(toks)]] == toks]
        if len(hits) <= occ:
            near = difflib.get_close_matches(toks[0], sorted({w['n'] for w in ws}), n=5)
            raise SpecError(f'word {phrase!r} occ {occ} not found ({len(hits)} occurrence(s)); close: {near}')
        return ws[hits[occ]:hits[occ] + len(toks)]

    def T(self, ref, kind='in'):
        if ref is None: return None
        if isinstance(ref, (int, float)): return float(ref)
        if isinstance(ref, str):
            if ref in ('end', 'speech_end'): return self.speech_end
            ref = {'word': ref}
        off = ref.get('offset')
        if 'min' in ref: return min(self.T(r, kind) for r in ref['min']) + (off or 0)
        if 'max' in ref: return max(self.T(r, kind) for r in ref['max']) + (off or 0)
        if 'word' in ref:
            edge = ref.get('edge', 'end' if kind == 'out' else 'start')
            ws = self.find(ref['word'], ref.get('occ', 0))
            return (ws[-1]['t1'] if edge == 'end' else ws[0]['t0']) + (self.DEF_OFF[kind] if off is None else off)
        if 'shot' in ref: return self.shot_start(ref['shot']) + (off or 0)
        if 't' in ref: return float(ref['t']) + (off or 0)
        raise SpecError(f'bad time reference {ref!r}')


# ---------------------------------------------------------------- face track on the output timeline
def face_track(plan, framing, faces, scenes, W=1080):
    """Per output frame: (cx, cy, w, ok, dx) of Meet's face in OUTPUT pixels.

    faces.json holds Haar detections [t, cx, cy, w] in source pixels (~10 per second). For each output frame we
    take the detections around its source time (same shot only), interpolate, and map them through that frame's
    crop (framing.json: x0, y0, cw, ch, dx). ok=False means no detection was close and the shot's median face,
    inflated by 30%, stands in - the keep-out zone is then deliberately larger.
    """
    FPS, SW = plan['fps'], plan['sw']
    cuts = [c for c in plan['clips']]
    mn = 95 * SW / 720
    F = np.array([d for d in faces if d[3] > mn], dtype=np.float64).reshape(-1, 4)
    scene_cuts = sorted(f / FPS for f in scenes)  # source shot changes (analysis.json 'scenes', in frames)

    def shot_at(t):
        return sum(1 for s in scene_cuts if t >= s - 1e-6)
    det_shot = np.array([shot_at(t) for t in F[:, 0]]) if len(F) else np.zeros(0)
    gw = float(np.median(F[:, 3])) if len(F) else SW * 0.25
    med = {}
    for s in set(det_shot.tolist()):
        b = F[det_shot == s]
        med[s] = np.median(b[:, 1:], axis=0)
    # a box on his hand or knee for a few frames: good detections just before and after agree with each other
    # and the box is far from both (a seated face cannot jump a face-width away and back within 0.7 s) -> drop it
    if len(F):
        off = np.array([np.hypot(d[1] - med[sh][0], d[2] - med[sh][1]) > 0.6 * med[sh][2]
                        for d, sh in zip(F, det_shot)])
        keep = np.ones(len(F), bool)
        for i in np.nonzero(off)[0]:
            same = (det_shot == det_shot[i]) & ~off
            prv = np.nonzero(same & (F[:, 0] < F[i, 0]) & (F[:, 0] >= F[i, 0] - 0.7))[0]
            nxt = np.nonzero(same & (F[:, 0] > F[i, 0]) & (F[:, 0] <= F[i, 0] + 0.7))[0]
            if not len(prv) or not len(nxt): continue
            p_, n_ = F[prv[-1]], F[nxt[0]]
            wr = max(p_[3], n_[3])
            if (np.hypot(p_[1] - n_[1], p_[2] - n_[2]) < 0.5 * wr
                    and min(np.hypot(F[i, 1] - q[1], F[i, 2] - q[2]) for q in (p_, n_)) > 1.0 * wr):
                keep[i] = False
        F, det_shot = F[keep], det_shot[keep]
    out = []
    for k in range(plan['total_frames']):
        c = next(c for c in cuts if c['out0'] <= k < c['out1'])
        if c.get('endcard'):
            out.append(None); continue
        ts = (c['src0'] + (0 if c.get('freeze') else k - c['out0']) + 0.5) / FPS
        sh = shot_at(ts)
        sel = F[det_shot == sh] if len(F) else F
        ok = True
        m = med.get(sh)
        hint = c.get('face_hint')
        if hint:                                   # face point given in plan.py --shot-frame: trust it over the detector
            m = np.array([hint[0], hint[1], hint[2] or gw])
            if len(sel):                           # only boxes on that face, at about that size
                sel = sel[(np.hypot(sel[:, 1] - m[0], sel[:, 2] - m[1]) < 0.6 * m[2])
                          & (sel[:, 3] > 0.6 * m[2]) & (sel[:, 3] < 1.6 * m[2])]
        if len(sel):
            d = np.abs(sel[:, 0] - ts)
            near = d <= 0.16
            if near.sum() >= 1:
                wts = 1.0 / (d[near] + 0.02)
                cx, cy, w = (sel[near, 1:] * wts[:, None]).sum(0) / wts.sum()
                # guard against a stray detection: if it disagrees with the shot median, widen the box
                if abs(cx - m[0]) > 0.6 * m[2] or abs(cy - m[1]) > 0.6 * m[2]:
                    ok = False; w = max(w, m[2]) * 1.3
            else:
                j = int(np.argmin(d))
                if d[j] <= 0.5:
                    cx, cy, w = sel[j, 1:]; w *= 1.15
                else:
                    cx, cy, w = m; w *= 1.3; ok = False
        elif m is not None:
            cx, cy, w = m; w *= 1.3; ok = False
        else:
            cx, cy, w = SW / 2, plan['sh'] * 0.3, SW * 0.4; ok = False
        x0, y0, cw, ch, dx = framing[k][:5]
        s = W / cw
        out.append(((cx - x0) * s + dx, (cy - y0) * s, w * s, ok, dx))
    return out


def keepout_boxes(track, fps, W=1080, H=1920, pad_t=0.25, ax=0.80, up=1.00, down=0.90):
    """Per output frame, the face keep-out rectangle (x0, y0, x1, y1) in output pixels, or None.

    Box around the face: x = cx +- ax*w, y = cy - up*w (hair) .. cy + down*w (chin and neck), then the union over
    +-pad_t seconds so a box is never late or early on motion. During a whip transition (dx != 0) the box spans the
    full width because the picture is sliding sideways.
    """
    n = len(track)
    raw = []
    for f in track:
        if f is None:
            raw.append(None); continue
        cx, cy, w, ok, dx = f
        x0, x1 = cx - ax * w, cx + ax * w
        if abs(dx) > 0.5:
            x0, x1 = 0, W
        raw.append((x0, cy - up * w, x1, cy + down * w))
    pad = int(round(pad_t * fps))
    boxes = []
    for k in range(n):
        if raw[k] is None:
            boxes.append(None); continue
        win = [raw[j] for j in range(max(0, k - pad), min(n, k + pad + 1)) if raw[j] is not None]
        boxes.append((max(0, min(b[0] for b in win)), max(0, min(b[1] for b in win)),
                      min(W, max(b[2] for b in win)), min(H, max(b[3] for b in win))))
    return boxes


def load_json(p):
    with open(p) as f:
        return json.load(f)
