#!/usr/bin/env python3
"""Step 4: render the re-cut base video in Meet's own look, plus the voice track.

  base.py WORKDIR

Reads plan.json; writes
  base.mp4       1080x1920 video only: his natural picture (a light clean-up, no film effects), static frames,
                 hard cuts, the held last frame if the plan asks for one
  framing.json   per output frame [x0, y0, cw, ch, 0]: the source crop; gfx.py uses it to track Meet's face on
                 every frame (the face keep-out zone). Also says whether the source already has his gradient.
  voice.npy      48 kHz stereo float32 voice track
If plan.json says the source has burned-in graphics (an already-edited export), the old name tag and the old
lower captions / illustrations are painted out first (clean.py), so the new ones do not double up.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from clean import static_overlay_mask, LowerCleaner

GRADE = 'eq=contrast=1.03:saturation=1.03'       # his footage is natural: only a light clean-up
W, H = 1080, 1920


def gradient_already_there(src, nframes, fps, sw, sh):
    """An edited export of his already carries the slate gradient: the bottom rows are dark and never change."""
    rows = []
    for i in np.linspace(5, nframes - 5, 16).astype(int):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{i / fps:.3f}', '-i', src, '-frames:v', '1',
                              '-vf', f'crop={sw}:{int(sh * 0.08)}:0:{int(sh * 0.89)}', '-f', 'rawvideo',
                              '-pix_fmt', 'gray', '-'], capture_output=True).stdout
        if raw: rows.append(np.frombuffer(raw, np.uint8).astype(np.float32))
    if len(rows) < 8: return False
    n = min(len(x) for x in rows)
    a = np.stack([r[:n] for r in rows])
    return bool(a.mean() < 90 and np.median(a.std(0)) < 4.0)


def main():
    WORK = sys.argv[1]
    plan = json.load(open(f'{WORK}/plan.json'))
    FPS, SW, SH = plan['fps'], plan['sw'], plan['sh']
    clips, total = plan['clips'], plan['total_frames']
    an = json.load(open(f'{WORK}/analysis.json'))

    burned = plan.get('burned_in')
    inpaint, lower, baked = None, None, False
    if burned:
        band_y = int(burned['band'] * SH)
        baked = gradient_already_there(plan['src'], an['nframes'], FPS, SW, SH)
        print(f"burned-in source: {'his gradient is already in the picture' if baked else 'no gradient found'}")
        m = static_overlay_mask(plan['src'], an['nframes'], FPS, SW, SH, band_y)
        if m is not None:
            ys, xs = np.nonzero(m)
            box = (max(0, xs.min() - 16), max(0, ys.min() - 16), min(SW, xs.max() + 17), min(SH, ys.max() + 17))
            print(f'painting out static overlay(s) in box {box} ({int(m.sum())} px)')
            Image.fromarray(m * 255).save(f'{WORK}/static_overlay_mask.png')
            inpaint = (m[box[1]:box[3], box[0]:box[2]], box)
        lower = LowerCleaner(plan['src'], an['nframes'], FPS, plan.get('scenes', an['scenes']), SW, SH, band_y)

    # ---- per-frame crop: static within a clip
    framing = []
    for k in range(total):
        c = next(c for c in clips if c['out0'] <= k < c['out1'])
        z = c['zoom']
        cw, ch = SW / z, SH / z
        x0 = min(max(c['fx'] - 0.5 * cw, 0), SW - cw)
        y0 = min(max(c['fy'] - 0.36 * ch, 0), SH - ch)
        framing.append([round(x0, 3), round(y0, 3), round(cw, 3), round(ch, 3), 0.0])
    json.dump(dict(frames=framing, clips=clips, gradient_baked=baked), open(f'{WORK}/framing.json', 'w'))

    vf = 'null' if burned else GRADE         # an edited export is already graded
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', plan['src'], '-vf', vf,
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
            state['idx'] += 1
            if state['idx'] < i: continue          # frames cut out of the edit need no clean-up
            arr = np.frombuffer(buf, np.uint8).reshape(SH, SW, 3)
            if inpaint is not None:
                m, (bx0, by0, bx1, by1) = inpaint
                arr = arr.copy()
                arr[by0:by1, bx0:bx1] = cv2.inpaint(np.ascontiguousarray(arr[by0:by1, bx0:bx1]), m, 6,
                                                    cv2.INPAINT_TELEA)
            if lower is not None:
                arr = lower.clean(state['idx'], arr)
            state['img'] = Image.fromarray(arr)
        return state['img']

    for k in range(total):
        c = next(c for c in clips if c['out0'] <= k < c['out1'])
        x0, y0, cw, ch, _ = framing[k]
        src_i = c['src0'] if c.get('freeze') else c['src0'] + (k - c['out0'])
        img = get_src(src_i)
        f = np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))).astype(np.float32)
        if c['zoom'] > 1.0:     # a punch-in is a little softer: give back some crispness
            f = cv2.addWeighted(f, 1.18, cv2.GaussianBlur(f, (0, 0), 1.4), -0.18, 0)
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
        if c.get('freeze'):
            parts.append(np.zeros((need, 2), np.float32)); continue
        seg = au[c['src0'] * spf: c['src1'] * spf].copy()
        prev_ok = i > 0 and not clips[i - 1].get('freeze') and clips[i - 1]['src1'] == c['src0']
        next_ok = i + 1 < len(clips) and not clips[i + 1].get('freeze') and clips[i + 1]['src0'] == c['src1']
        if not prev_ok: seg[:fade] *= np.linspace(0, 1, fade)[:, None]
        if not next_ok: seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        if len(seg) < need: seg = np.vstack([seg, np.zeros((need - len(seg), 2), np.float32)])
        parts.append(seg[:need])
    voice = np.vstack(parts)
    np.save(f'{WORK}/voice.npy', voice)
    n_punch = sum(1 for c in clips if c['zoom'] > 1.0)
    print(f'base.mp4 {total / FPS:.2f}s ({len(clips)} clips, {n_punch} punched in), voice {len(voice) / SR:.2f}s')


if __name__ == '__main__':
    main()
