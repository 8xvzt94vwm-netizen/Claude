#!/usr/bin/env python3
"""Step 4: render the re-cut base video in Meet's cinematic look, plus the voice track.

  base.py WORKDIR --spec SPEC.json

Reads plan.json (+ spec.json to find the depth titles); writes
  base.mp4       1080x1920 video only: warm film grade, fine grain, soft vignette, drifting frame,
                 whip-blur transitions at shot changes, series end card (clean, ungraded) at the end
  framing.json   per output frame [x0, y0, cw, ch, dx]: the source crop and the whip offset; gfx.py uses it to
                 track Meet's face on every frame (the face keep-out zone)
  voice.npy      48 kHz stereo float32 voice track
Clips that sit under a depth title (text BEHIND Meet) are framed at 1.0x so there is headroom above his head.
If plan.json says the source has burned-in graphics, static overlays (a corner name tag, a watermark) are
painted out with inpainting.
"""
import argparse, json, math, shutil, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import Timeline, depth_windows, SpecError

# warm mids, slightly cool shadows, gentle contrast: a film look that keeps skin natural
GRADE = ('eq=contrast=1.06:saturation=1.03:gamma=0.98,'
         'colorbalance=rs=-0.02:gs=0.0:bs=0.03:rm=0.035:gm=0.005:bm=-0.03:rh=0.015:bh=-0.01')
W, H = 1080, 1920
WHIP_OUT, WHIP_IN = 4, 5          # frames of whip on each side of a shot change
WHIP_DIST = 0.55 * W


def ease_io(x): return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))
def ease_in3(x): x = min(1, max(0, x)); return x ** 3
def ease_out3(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3


def static_overlay_mask(src, nframes, fps, sw, sh, lower):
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
    m[int(sh * lower):] = 0                   # the lower band is covered by the page anyway
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for j in range(1, n):
        x, y, w, h, area = st[j]
        if 6 <= area <= 6000 and h <= 90 and w <= sw * 0.6:
            keep[lab == j] = 1
    if keep.sum() == 0: return None
    keep = cv2.dilate(keep, np.ones((13, 13), np.uint8))       # also swallows the overlay's drop shadow
    # merge letters of one tag into a single box-ish region so inpainting fills it in one go
    keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((15, 31), np.uint8))
    return keep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('work')
    ap.add_argument('--spec', default=None, help='spec.json (to frame depth-title clips wide)')
    a = ap.parse_args()
    WORK = a.work
    shutil.rmtree(f'{WORK}/seg', ignore_errors=True)    # person mattes belong to the previous base.mp4
    plan = json.load(open(f'{WORK}/plan.json'))
    FPS, SW, SH = plan['fps'], plan['sw'], plan['sh']
    clips, total = plan['clips'], plan['total_frames']

    # ---- depth titles need headroom: frame their clips at 1.0x
    if a.spec:
        tl = Timeline(plan)
        try:
            wins = depth_windows(json.load(open(a.spec)), tl)
        except SpecError as e:
            sys.exit(f'spec error: {e}')
        for c in clips:
            if c.get('endcard'): continue
            t0, t1 = c['out0'] / FPS, c['out1'] / FPS
            if any(min(t1, y) - max(t0, x) > 0.05 for x, y in wins):
                c.update(zoom=1.0, push=0.02, depth=True)

    # ---- end card: the series PNG exactly as designed (no grade, no grain) so every episode ends identically
    card = None
    if plan.get('endcard'):
        card = Image.open(plan['endcard']['path']).convert('RGB').resize((SW, SH), Image.LANCZOS)

    inpaint = None
    if plan.get('burned_in'):
        an = json.load(open(f'{WORK}/analysis.json'))
        inpaint = static_overlay_mask(plan['src'], an['nframes'], FPS, SW, SH, plan['burned_in']['lower'])
        if inpaint is not None:
            ys, xs = np.nonzero(inpaint)
            box = (max(0, xs.min() - 16), max(0, ys.min() - 16), min(SW, xs.max() + 17), min(SH, ys.max() + 17))
            print(f'painting out static overlay(s) in box {box} ({int(inpaint.sum())} px)')
            Image.fromarray(inpaint * 255).save(f'{WORK}/static_overlay_mask.png')
            inpaint = (inpaint[box[1]:box[3], box[0]:box[2]], box)

    # ---- grain bank + vignette
    rng = np.random.default_rng(7)
    grain = []
    for _ in range(24):
        g = rng.standard_normal((H // 2, W // 2)).astype(np.float32) * 3.4
        grain.append(cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)[..., None])
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.46) / (H * 0.62)) ** 2)
    vig = (1 - 0.24 * np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6)[..., None].astype(np.float32)

    # ---- per-frame crop + whip offsets
    entries = [c['out0'] for c in clips if c.get('scene_entry') and not c.get('endcard')]
    whip = {}
    for K in entries:
        for i in range(1, WHIP_OUT + 1):          # outgoing: accelerate to the left
            whip[K - WHIP_OUT - 1 + i] = -WHIP_DIST * ease_in3(i / (WHIP_OUT + 1))
        for j in range(WHIP_IN):                  # incoming: arrive from the right and settle
            whip[K + j] = WHIP_DIST * (1 - ease_out3((j + 1) / (WHIP_IN + 1)))
    framing = []
    for k in range(total):
        c = next(c for c in clips if c['out0'] <= k < c['out1'])
        dur = c['out1'] - c['out0']
        u = (k - c['out0']) / max(1, dur - 1)
        z = c['zoom'] * (1 + c['push'] * ease_io(u))
        cw, ch = SW / z, SH / z
        fx = c['fx'] + c.get('drift', 0) * 0.014 * SW * (ease_io(u) - 0.5) / max(1.0, c['zoom'])
        x0 = min(max(fx - 0.5 * cw, 0), SW - cw)
        y0 = min(max(c['fy'] - 0.45 * ch, 0), SH - ch)
        dx = 0.0 if c.get('endcard') else whip.get(k, 0.0)
        framing.append([round(x0, 3), round(y0, 3), round(cw, 3), round(ch, 3), round(dx, 2)])
    json.dump(dict(frames=framing, clips=clips), open(f'{WORK}/framing.json', 'w'))

    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', plan['src'], '-vf', GRADE,
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12',
                            '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                            '-color_trc', 'bt709', f'{WORK}/base.mp4'], stdin=subprocess.PIPE)
    fsize = SW * SH * 3
    state = dict(idx=-1, img=None)

    def get_src(i):
        while state['idx'] < i:
            buf = dec.stdout.read(fsize)
            if len(buf) < fsize: break
            arr = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3)
            if inpaint is not None:
                m, (bx0, by0, bx1, by1) = inpaint
                arr = arr.copy()
                arr[by0:by1, bx0:bx1] = cv2.inpaint(np.ascontiguousarray(arr[by0:by1, bx0:bx1]), m, 6,
                                                    cv2.INPAINT_TELEA)
            state['img'] = Image.fromarray(arr); state['idx'] += 1
        return state['img']

    prev_dx = 0.0
    for k in range(total):
        c = next(c for c in clips if c['out0'] <= k < c['out1'])
        x0, y0, cw, ch, dx = framing[k]
        if c.get('endcard'):
            out = np.asarray(card.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)))
            enc.stdin.write(np.ascontiguousarray(out).tobytes())
            continue
        img = get_src(c['src0'] + (k - c['out0']))
        f = np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))).astype(np.float32)
        f = cv2.addWeighted(f, 1.30, cv2.GaussianBlur(f, (0, 0), 1.6), -0.30, 0)   # crisp, not crunchy
        if dx != 0.0:
            f = np.roll(f, int(round(dx)), axis=1)
            L = int(min(W * 0.4, abs(dx - prev_dx) * 0.9 + abs(dx) * 0.08))
            if L >= 3: f = cv2.blur(f, (L, 1))
        prev_dx = dx
        f = f * vig + grain[k % 24]
        enc.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
        if k % 150 == 0: print('frame', k, '/', total, flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()

    # ---------------- voice track (from the untouched original audio)
    SR = 48000
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', plan['source'], '-vn', '-ac', '2', '-ar', str(SR),
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    au = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    spf = SR // FPS
    fade = int(0.006 * SR)
    parts = []
    for i, c in enumerate(clips):
        need = (c['out1'] - c['out0']) * spf
        if c.get('endcard'):
            parts.append(np.zeros((need, 2), np.float32)); continue
        seg = au[c['src0'] * spf: c['src1'] * spf].copy()
        prev_ok = i > 0 and not clips[i - 1].get('endcard') and clips[i - 1]['src1'] == c['src0']
        next_ok = i + 1 < len(clips) and not clips[i + 1].get('endcard') and clips[i + 1]['src0'] == c['src1']
        if not prev_ok: seg[:fade] *= np.linspace(0, 1, fade)[:, None]
        if not next_ok: seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        if len(seg) < need: seg = np.vstack([seg, np.zeros((need - len(seg), 2), np.float32)])
        parts.append(seg[:need])
    voice = np.vstack(parts)
    np.save(f'{WORK}/voice.npy', voice)
    n_depth = sum(1 for c in clips if c.get('depth'))
    print(f'base.mp4 {total / FPS:.2f}s ({n_depth} clip(s) framed wide for depth titles, '
          f'{len(entries)} whip transition(s)), voice {len(voice) / SR:.2f}s')


if __name__ == '__main__':
    main()
