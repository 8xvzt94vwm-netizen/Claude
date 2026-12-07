#!/usr/bin/env python3
"""Step 3: render the re-cut base video (1080x1920, punch-in framing, light grade) and the voice track.

  base.py WORKDIR

Reads plan.json; writes base.mp4 (video only) and voice.npy (48 kHz stereo float32).
The end card is rendered from the series PNG with the same grade and the same slow push as the footage.
"""
import json, math, subprocess, sys
import numpy as np
from PIL import Image

GRADE = 'eq=contrast=1.04:saturation=1.10:gamma=1.01'
W, H = 1080, 1920


def ease_io(x): return 0.5 - 0.5 * math.cos(math.pi * min(1, max(0, x)))
def ease_out3(x): x = min(1, max(0, x)); return 1 - (1 - x) ** 3


def main():
    WORK = sys.argv[1]
    plan = json.load(open(f'{WORK}/plan.json'))
    FPS, SW, SH = plan['fps'], plan['sw'], plan['sh']
    clips, total = plan['clips'], plan['total_frames']

    card = None
    if plan.get('endcard'):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', plan['endcard']['path'], '-vf',
                              f'scale={SW}:{SH}:flags=lanczos,format=yuv420p,{GRADE}', '-frames:v', '1',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
        card = Image.frombuffer('RGB', (SW, SH), raw, 'raw', 'RGB', 0, 1).copy()

    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', plan['src'], '-vf', GRADE,
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-vf', 'unsharp=5:5:0.45:5:5:0', '-c:v', 'libx264',
                            '-preset', 'medium', '-crf', '12', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709',
                            '-color_primaries', 'bt709', '-color_trc', 'bt709', f'{WORK}/base.mp4'],
                           stdin=subprocess.PIPE)
    fsize = SW * SH * 3
    state = dict(idx=-1, img=None)

    def get_src(i):
        while state['idx'] < i:
            buf = dec.stdout.read(fsize)
            if len(buf) < fsize: break
            state['img'] = Image.frombuffer('RGB', (SW, SH), buf, 'raw', 'RGB', 0, 1); state['idx'] += 1
        return state['img']

    for k in range(total):
        c = next(c for c in clips if c['out0'] <= k < c['out1'])
        img = card if c.get('endcard') else get_src(c['src0'] + (k - c['out0']))
        dur = c['out1'] - c['out0']
        z = c['zoom'] * (1 + c['push'] * ease_io((k - c['out0']) / max(1, dur - 1)))
        if c['scene_entry']:
            z *= 1 + 0.07 * (1 - ease_out3((k - c['out0']) / (0.28 * FPS)))
        cw, ch = SW / z, SH / z
        x0 = min(max(c['fx'] - 0.5 * cw, 0), SW - cw)
        y0 = min(max(c['fy'] - 0.45 * ch, 0), SH - ch)
        enc.stdin.write(img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)).tobytes())
        if k % 150 == 0: print('frame', k, '/', total, flush=True)
    enc.stdin.close(); enc.wait(); dec.kill()

    # ---------------- voice track (from the untouched original audio)
    SR = 48000
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', plan['source'], '-vn', '-ac', '2', '-ar', str(SR),
                          '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).reshape(-1, 2)
    spf = SR // FPS
    fade = int(0.006 * SR)
    parts = []
    for i, c in enumerate(clips):
        need = (c['out1'] - c['out0']) * spf
        if c.get('endcard'):
            parts.append(np.zeros((need, 2), np.float32)); continue
        seg = a[c['src0'] * spf: c['src1'] * spf].copy()
        prev_ok = i > 0 and not clips[i - 1].get('endcard') and clips[i - 1]['src1'] == c['src0']
        next_ok = i + 1 < len(clips) and not clips[i + 1].get('endcard') and clips[i + 1]['src0'] == c['src1']
        if not prev_ok: seg[:fade] *= np.linspace(0, 1, fade)[:, None]
        if not next_ok: seg[-fade:] *= np.linspace(1, 0, fade)[:, None]
        if len(seg) < need: seg = np.vstack([seg, np.zeros((need - len(seg), 2), np.float32)])
        parts.append(seg[:need])
    voice = np.vstack(parts)
    np.save(f'{WORK}/voice.npy', voice)
    print(f'base.mp4 {total / FPS:.2f}s, voice {len(voice) / SR:.2f}s')


if __name__ == '__main__':
    main()
