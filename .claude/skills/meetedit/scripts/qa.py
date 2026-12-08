#!/usr/bin/env python3
"""Step 5: check the finished reel before delivering it.

  qa.py WORKDIR OUT.mp4

Prints duration, resolution, integrated loudness / true peak, and whether the last frame carries the
series call to action. Writes WORKDIR/qa_sheet.jpg (a frame every ~1.2 s) to look at.
"""
import json, math, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def main():
    WORK, OUT = sys.argv[1], sys.argv[2]
    plan = json.load(open(f'{WORK}/plan.json'))
    pr = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', OUT],
                                   capture_output=True, text=True, check=True).stdout)
    v = next(s for s in pr['streams'] if s['codec_type'] == 'video')
    dur = float(pr['format']['duration']); size = int(pr['format']['size'])
    ok = True
    print(f"video {v['width']}x{v['height']} {v['r_frame_rate']} fps, {dur:.2f}s, {size / 1e6:.1f} MB")
    exp = plan['total_frames'] / plan['fps']
    if abs(dur - exp) > 0.1: print(f'  WARNING: expected {exp:.2f}s'); ok = False

    err = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', OUT, '-af', 'ebur128=peak=true', '-f', 'null',
                          '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[0-9.]+) LUFS', err)[-1])
    TP = float(re.findall(r'Peak:\s+(-?[0-9.]+) dBFS', err)[-1])
    print(f'loudness {I:.1f} LUFS (target -14), true peak {TP:.1f} dBFS (max -1.0)')
    if abs(I + 14) > 1.0 or TP > -1.0: print('  WARNING: loudness off target'); ok = False

    # ending check: the series call to action is on the last frame (bright cream + coral type in the lower band)
    if plan.get('cta'):
        last = subprocess.run(['ffmpeg', '-v', 'error', '-sseof', '-0.15', '-i', OUT, '-frames:v', '1', '-f',
                               'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        a = np.frombuffer(last[:1080 * 1920 * 3], np.uint8).reshape(1920, 1080, 3).astype(int)[1200:1500]
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        cream = ((R > 225) & (G > 215) & (B > 190)).sum(); coral = ((R > 200) & (R - G > 70) & (G - B > 15)).sum()
        has = cream > 2000 and coral > 2000
        print(f"ending: '{' / '.join(t for t, _ in plan['cta']['lines'])}' on the last frame -> "
              f"{'PRESENT' if has else 'NOT FOUND'}")
        ok &= has

    # contact sheet
    n = max(12, min(36, int(dur / 1.2)))
    times = [dur * (i + 0.5) / n for i in range(n)]
    cols = 6; rows = math.ceil(n / cols); tw, th = 180, 320
    sheet = Image.new('RGB', (cols * tw, rows * th), (0, 0, 0))
    for i, t in enumerate(times):
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.2f}', '-i', OUT, '-frames:v', '1', '-f', 'rawvideo',
                              '-pix_fmt', 'rgb24', '-s', f'{tw}x{th}', '-'], capture_output=True).stdout
        if len(raw) < tw * th * 3: continue
        im = Image.frombuffer('RGB', (tw, th), raw, 'raw', 'RGB', 0, 1)
        ImageDraw.Draw(im).text((6, 4), f'{t:.1f}s', fill=(255, 255, 0), stroke_width=2, stroke_fill=(0, 0, 0))
        sheet.paste(im, ((i % cols) * tw, (i // cols) * th))
    sheet.save(f'{WORK}/qa_sheet.jpg', quality=85)
    print('contact sheet ->', f'{WORK}/qa_sheet.jpg')
    print('QA', 'PASSED' if ok else 'HAS WARNINGS')


if __name__ == '__main__':
    main()
