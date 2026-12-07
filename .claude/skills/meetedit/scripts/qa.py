#!/usr/bin/env python3
"""Step 5: check the finished reel before delivering it.

  qa.py WORKDIR OUT.mp4

Prints duration, resolution, integrated loudness / true peak, and whether the last frame is the
series end card. Writes WORKDIR/qa_sheet.jpg (a frame every ~1.2 s) to look at.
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

    # end card check: compare the last frame with the series image at thumbnail size
    if plan.get('endcard'):
        last = subprocess.run(['ffmpeg', '-v', 'error', '-sseof', '-0.1', '-i', OUT, '-frames:v', '1', '-f', 'rawvideo',
                               '-pix_fmt', 'gray', '-s', '72x128', '-'], capture_output=True).stdout
        a = np.frombuffer(last[:72 * 128], np.uint8).astype(np.float32).reshape(128, 72)
        # the card is shown with a slow push-in: crop the PNG exactly like base.py does on the last frame
        c = plan['clips'][-1]; SW, SH = plan['sw'], plan['sh']
        png = Image.open(plan['endcard']['path']).convert('L').resize((SW, SH), Image.LANCZOS)
        z = c['zoom'] * (1 + c['push']); cw, ch = SW / z, SH / z
        x0 = min(max(c['fx'] - 0.5 * cw, 0), SW - cw); y0 = min(max(c['fy'] - 0.45 * ch, 0), SH - ch)
        b = np.asarray(png.resize((72, 128), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)), np.float32)
        d = float(np.abs(a - b).mean())
        same = d < 8
        print(f"end card: last frame vs {plan['endcard']['name']} image distance {d:.1f} -> "
              f"{'MATCHES' if same else 'DOES NOT MATCH'}")
        ok &= same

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
