"""Paint out graphics that are already burned into the source (only for already-edited exports, --burned-in).

Two kinds:
  static overlays   a name tag / watermark that never changes: found from pixels that never change, inpainted.
  lower graphics    captions and illustrations that come and go in the lower band (y >= band_y): for every shot
                    a clean plate of the band is built (per-pixel median of the frames, ignoring graphics), then on
                    every frame the pixels that differ from the plate AND hold still (graphics hold still, hands
                    move) or have the exact caption colours are replaced by the plate, with a soft edge.
The stillness test only runs around small captions (his illustrations never appear without one), so hands resting
on the desk under a headline are left alone. Where Meet has moved since the plate (the plate disagrees with the
frame right around a graphic), the graphic is filled from its surroundings in the frame itself instead.
"""
import subprocess
import numpy as np
import cv2


def _decode(src, w, h, vf, start=None, n=None):
    cmd = ['ffmpeg', '-v', 'error']
    if start is not None: cmd += ['-ss', f'{start:.4f}']
    cmd += ['-i', src]
    if n is not None: cmd += ['-frames:v', str(n)]
    cmd += ['-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True).stdout
    k = len(raw) // (w * h * 3)
    return np.frombuffer(raw[:k * w * h * 3], np.uint8).reshape(k, h, w, 3)


def static_overlay_mask(src, nframes, fps, sw, sh, band_y):
    """Pixels that never change across the whole video and are bright: burned-in name tags / watermarks."""
    idx = np.linspace(5, nframes - 5, 48).astype(int)
    stack = []
    for i in idx:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{i / fps:.3f}', '-i', src, '-frames:v', '1',
                              '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
        if len(raw) >= sw * sh: stack.append(np.frombuffer(raw[:sw * sh], np.uint8).reshape(sh, sw))
    if len(stack) < 12: return None
    a = np.stack(stack).astype(np.float32)
    m = ((a.std(0) < 6.0) & (a.mean(0) > 80)).astype(np.uint8)
    m[band_y:] = 0                            # the lower band is handled by LowerCleaner
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for j in range(1, n):
        x, y, w, h, area = st[j]
        if 6 <= area <= 6000 and h <= 90 and w <= sw * 0.6:
            keep[lab == j] = 1
    if keep.sum() == 0: return None
    keep = cv2.dilate(keep, np.ones((13, 13), np.uint8))       # also swallows the overlay's drop shadow
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((15, 31), np.uint8))
    return keep


def _text_colour(a, loose=False):
    """Pixels with the house caption colours (cream / coral). a: int16 RGB. loose also catches thin,
    anti-aliased coral strokes (doodles, swashes)."""
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    cream = (R > 205) & (G > 190) & (B > 160) & (R >= G) & (G >= B - 4) & (R - B < 70)
    if loose:
        coral = (R > 150) & (R - G > 52) & (G - B > 8) & (R - B > 72)
    else:
        coral = (R > 175) & (R - G > 72) & (G - B > 12)
    return cream | coral


class LowerCleaner:
    """clean(i, frame) -> frame with the burned-in lower graphics replaced by the shot's clean plate.

    Plate (per shot): the median of the shot's graphics-free frames (no caption colours in the caption zone, and
    none within 3 frames, so fades are excluded too). A shot without such frames gets a per-pixel median of the
    samples that no graphic covers (text nearby, or the illustration zone while a small caption is up), with
    never-uncovered spots filled smoothly from around them.
    Mask (per frame): caption-coloured pixels that differ from the plate (text, swashes, strikes, doodles), plus
    pixels that differ strongly from the plate and hold still for a third of a second (illustrations), filled out
    to the illustration's outline, plus the moving rim of an illustration that is still popping in.
    """
    ILL_TOP, ILL_BOT, CAP_SMALL = 1030, 1480, 1470

    def __init__(self, src, nframes, fps, scenes, sw, sh, band_y, log=print):
        import warnings
        self.sw, self.sh, self.y = sw, sh, int(band_y)
        self.bh = sh - self.y
        hw, hh = sw // 2, self.bh // 2
        self.hw, self.hh = hw, hh
        r = lambda yy: int(np.clip((yy - self.y) // 2, 0, hh))
        self.cap_y = r(1130)
        vf = f'crop={sw}:{self.bh}:0:{self.y},scale={hw}:{hh}:flags=area'
        log(f'burned-in cleanup: reading the lower band (y >= {self.y}) of {nframes} frames')
        self.small = _decode(src, hw, hh, vf)                      # all frames, half resolution
        n = len(self.small)
        self.cuts = [0] + sorted(s for s in scenes if 0 < s < n) + [n]
        k25 = np.ones((25, 25), np.uint8)
        cover, self.has_small, count = [], [], []
        for f in self.small:
            T = _text_colour(f.astype(np.int16)); T[:self.cap_y] = False
            count.append(int(T[r(1180):].sum()))
            c = cv2.dilate(T.astype(np.uint8), k25).astype(bool)
            sm_cap = T[r(self.CAP_SMALL):].sum() > 40
            if sm_cap:
                c[r(self.ILL_TOP):r(self.ILL_BOT), 25:hw - 25] = True
            cover.append(c); self.has_small.append(sm_cap)
        busy = np.array(count) >= 20
        self.plates, self.plates_small, info = [], [], []
        for a, b in zip(self.cuts, self.cuts[1:]):
            clean = [i for i in range(a, b) if not busy[max(a, i - 3):min(b, i + 4)].any()]
            if len(clean) >= 3:
                if len(clean) > 15:
                    clean = [clean[int(round(k))] for k in np.linspace(0, len(clean) - 1, 15)]
                fr = [_decode(src, sw, self.bh, f'crop={sw}:{self.bh}:0:{self.y}', start=i / fps, n=1)[0]
                      for i in clean]
                plate = np.median(np.stack(fr), 0).astype(np.uint8)
                ps = cv2.resize(plate, (hw, hh), interpolation=cv2.INTER_AREA)
                info.append(f'{len(clean)} clean frames')
            else:
                acc = []
                for i in range(a, b, 2):
                    cv_ = np.zeros((hh, hw), bool)
                    for j in range(max(a, i - 6), min(b, i + 7), 3):
                        cv_ |= cover[j]
                    x = self.small[i].astype(np.float32)
                    x[cv_] = np.nan
                    acc.append(x)
                acc = np.stack(acc)
                with warnings.catch_warnings():
                    warnings.simplefilter('ignore')
                    p = np.nanmedian(acc, 0)
                nclean = (~np.isnan(acc[..., 0])).sum(0)
                holes = (nclean < max(3, int(0.15 * len(acc)))).astype(np.uint8)
                if holes.any():
                    holes = cv2.dilate(holes, np.ones((5, 5), np.uint8))
                    base = np.nan_to_num(p, nan=0.0).clip(0, 255).astype(np.uint8)
                    p = cv2.inpaint(base, holes, 9, cv2.INPAINT_TELEA).astype(np.float32)
                ps = np.clip(p, 0, 255).astype(np.uint8)
                plate = cv2.resize(ps, (sw, self.bh), interpolation=cv2.INTER_CUBIC)
                info.append(f'per-pixel plate ({100 * holes.mean():.0f}% filled)')
            self.plates.append(plate); self.plates_small.append(ps)
        self.dark = [cv2.cvtColor(p, cv2.COLOR_RGB2GRAY) < 110 for p in self.plates]
        # while an illustration is up, Meet's hands may move behind it: a person matte keeps them
        self.person = {}
        want = [i for i in range(n) if self.has_small[i]]
        if want:
            from seg import person_prob_lowres
            log(f'burned-in cleanup: person matte on {len(want)} illustration frame(s)')
            dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-vf', 'scale=360:640', '-f', 'rawvideo',
                                    '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            ws, y3 = set(want), int(round(self.y / 3))
            for i in range(n):
                buf = dec.stdout.read(360 * 640 * 3)
                if len(buf) < 360 * 640 * 3: break
                if i in ws:
                    pr = person_prob_lowres(np.frombuffer(buf, np.uint8).reshape(640, 360, 3))
                    self.person[i] = cv2.resize(pr[y3:], (hw, hh), interpolation=cv2.INTER_LINEAR) > 0.5
            dec.kill()
        log('burned-in cleanup: shot plates: ' + '; '.join(info))
        self.masks = self._masks()
        self.n = n
        self.small = None                       # free the half-resolution stack (~1 GB for a 40 s reel)
        log(f'burned-in cleanup: graphics found on {sum(1 for m in self.masks if m is not None)} of {n} frame(s)')

    def shot(self, i):
        return max(0, sum(1 for c in self.cuts[1:-1] if i >= c))

    def _masks(self):
        n = len(self.small)
        out = [None] * n
        k3 = np.ones((3, 3), np.uint8)
        for i in range(n):
            s = self.shot(i)
            P = self.plates_small[s].astype(np.int16)
            a, b = self.cuts[s], self.cuts[s + 1]
            f = self.small[i].astype(np.int16)
            D = np.abs(f - P).max(-1)

            def still(js):
                if not all(a <= j < b for j in js): return np.zeros(D.shape, bool)
                m = np.ones(D.shape, bool)
                for j in js:
                    m &= np.abs(f - self.small[j].astype(np.int16)).max(-1) < 14
                return m
            T = _text_colour(f) & (D > 20)
            T[:self.cap_y] = False
            # his illustrations only ever come with the small captions; in headline-only frames a still
            # difference is Meet himself resting his hands, so the stillness test runs only around small captions
            if any(self.has_small[max(0, i - 6):i + 7]):
                ill = (D > 30) & (still((i - 5, i - 10)) | still((i + 5, i + 10)))
            else:
                ill = np.zeros(D.shape, bool)
            ill = cv2.morphologyEx(ill.astype(np.uint8), cv2.MORPH_OPEN, k3)
            nl, lab, st, _ = cv2.connectedComponentsWithStats(ill, 8)
            keep = np.zeros_like(ill)
            for j in range(1, nl):
                if st[j, 4] >= 30: keep[lab == j] = 1
            if i in self.person:                  # illustration frames: anything new that is not Meet
                z = np.zeros(D.shape, bool)
                z[max(0, (self.ILL_TOP - self.y) // 2):max(0, (self.ILL_BOT - self.y) // 2)] = True
                keep |= (z & (D > 30) & ~self.person[i]).astype(np.uint8)
                keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, k3)
            if keep.any():
                if self.has_small[i]:            # an illustration is one solid object: fill out its outline
                    big = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
                    cs, _ = cv2.findContours(big, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                    solid = np.zeros_like(keep)
                    for c in cs:
                        if cv2.contourArea(c) >= 600:
                            cv2.drawContours(solid, [cv2.convexHull(c)], -1, 1, -1)
                    keep |= solid & (D > 24).astype(np.uint8)
                near = cv2.dilate(keep, np.ones((31, 31), np.uint8)).astype(bool)
                keep |= (near & (D > 30)).astype(np.uint8)
            m = cv2.dilate(T.astype(np.uint8), np.ones((5, 5), np.uint8)) | cv2.dilate(keep, k3)
            out[i] = m if m.any() else None
        return out

    def clean(self, i, frame):
        if i >= self.n: return frame
        s = self.shot(i)
        P = self.plates[s]
        band = frame[self.y:]
        sw, bh = self.sw, self.bh
        # thin strokes (doodles, swashes, strike lines) only show at full resolution; look for them where the
        # plate is dark (under the gradient), where skin is never that colourful
        bi = band.astype(np.int16)
        diff = np.abs(bi - P).max(-1)
        T = _text_colour(bi, loose=True) & self.dark[s] & (diff > 20)
        m = cv2.dilate(T.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32)
        if self.masks[i] is not None:
            m = np.maximum(m, cv2.resize(self.masks[i].astype(np.float32), (sw, bh),
                                         interpolation=cv2.INTER_LINEAR))
        if not m.any(): return frame
        m = np.clip(cv2.GaussianBlur(m, (0, 0), 2.5) * 2.0, 0, 1)
        # Is the plate still right around the graphic? Where Meet has moved since (hands, apple), the plate would
        # paint his old pose into the letters, so fill from the frame's own surroundings there instead.
        q4 = (sw // 4, bh // 4)
        hard = cv2.resize(m, q4, interpolation=cv2.INTER_AREA) > 0.01
        valid = (~hard).astype(np.float32)
        dq = cv2.resize(diff.astype(np.float32), q4, interpolation=cv2.INTER_AREA) * valid
        agree = np.zeros(hard.shape, np.float32)
        got = np.zeros(hard.shape, bool)
        for sig in (5, 14, 40):
            den = cv2.GaussianBlur(valid, (0, 0), sig)
            ok = (den > 0.04) & ~got
            agree[ok] = (cv2.GaussianBlur(dq, (0, 0), sig) / np.maximum(den, 1e-4))[ok]
            got |= ok
        wp = np.clip((34.0 - agree) / 16.0, 0, 1)
        wp = cv2.resize(wp, (sw, bh), interpolation=cv2.INTER_LINEAR)
        P = P.astype(np.float32)
        if (wp[m > 0.02] < 0.97).any():
            h2 = (sw // 2, bh // 2)
            small = cv2.resize(band, h2, interpolation=cv2.INTER_AREA)
            ms = cv2.dilate((cv2.resize(m, h2, interpolation=cv2.INTER_AREA) > 0.01).astype(np.uint8),
                            np.ones((3, 3), np.uint8))
            inp = cv2.resize(cv2.inpaint(small, ms, 5, cv2.INPAINT_TELEA), (sw, bh),
                             interpolation=cv2.INTER_LINEAR).astype(np.float32)
            fill = P * wp[..., None] + inp * (1 - wp[..., None])
        else:
            fill = P
        m = m[..., None]
        out = frame.copy()
        out[self.y:] = np.clip(band.astype(np.float32) * (1 - m) + fill * m, 0, 255).astype(np.uint8)
        return out
