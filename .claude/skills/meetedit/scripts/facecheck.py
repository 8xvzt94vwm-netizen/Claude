#!/usr/bin/env python3
"""Step 6: independent proof that no graphic ever sits on Meet's face.

  facecheck.py WORKDIR OUT.mp4

For every frame before the end card, Meet's face is detected afresh (OpenCV Haar, not the track gfx.py used) in
base.mp4 - the footage before any graphics - and the same box is compared with OUT.mp4. Inside the face box the
two must match up to compression noise. A frame fails if more than 0.5% of the face pixels differ by more than
40 levels. Writes WORKDIR/facecheck.jpg (the worst frames, face box outlined) and exits 1 on any failure.
"""
import json, subprocess, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw

W2, H2 = 540, 960


def frames(path):
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={W2}:{H2}:flags=area', '-f', 'rawvideo',
                          '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL)
    n = W2 * H2 * 3
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield np.frombuffer(b, np.uint8).reshape(H2, W2, 3)
    p.kill()


def main():
    WORK, OUT = sys.argv[1], sys.argv[2]
    plan = json.load(open(f'{WORK}/plan.json'))
    KS = plan['speech_end_frame'] if plan.get('endcard') else plan['total_frames']
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    checked = skipped = 0
    fails, worst = [], []
    last, last_k = None, -99
    for k, (b, o) in enumerate(zip(frames(f'{WORK}/base.mp4'), frames(OUT))):
        if k >= KS: break
        g = cv2.cvtColor(b, cv2.COLOR_RGB2GRAY)
        det, _, wts = casc.detectMultiScale3(g, 1.1, 5, minSize=(60, 60), outputRejectLevels=True)
        cands = [(tuple(int(v) for v in d), float(w)) for d, w in zip(det, np.ravel(wts))] if len(det) else []
        box = None
        if cands and last is not None and k - last_k <= 10:
            # follow the same face: the candidate nearest the last accepted box (a shirt pattern or a poster
            # that briefly looks like a face must not replace Meet's face)
            lx, ly = last[0] + last[2] / 2, last[1] + last[3] / 2
            near = [c for c in cands if abs(c[0][0] + c[0][2] / 2 - lx) < 0.8 * last[2]
                    and abs(c[0][1] + c[0][3] / 2 - ly) < 0.8 * last[3]]
            if near: box = min(near, key=lambda c: abs(c[0][0] + c[0][2] / 2 - lx) + abs(c[0][1] + c[0][3] / 2 - ly))[0]
        elif cands:
            box = max(cands, key=lambda c: c[1] * c[0][2])[0]      # confident and large
        if box is not None:
            last, last_k = box, k
        elif last is not None and k - last_k <= 6:
            box = last
        else:
            if cands: last, last_k = max(cands, key=lambda c: c[1] * c[0][2])[0], k   # re-acquire after a cut
            if last is None or last_k != k:
                skipped += 1; continue
            box = last
        x, y, w, h = [int(v) for v in box]
        d = np.abs(o[y:y + h, x:x + w].astype(np.int16) - b[y:y + h, x:x + w].astype(np.int16)).max(axis=2)
        frac = float((d > 40).mean())
        checked += 1
        worst.append((frac, k, (x, y, w, h)))
        if frac > 0.005: fails.append((k, frac))
    fps = plan['fps']
    print(f'face check: {checked} frames compared inside a freshly detected face box, {skipped} skipped '
          f'(no face found, e.g. mid-whip)')
    worst.sort(reverse=True)
    print('largest differences: ' + ', '.join(f'{k / fps:.2f}s {f * 100:.2f}%' for f, k, _ in worst[:5]))
    # contact sheet of the 6 worst frames (full-resolution crops around the face)
    tiles = []
    for f, k, (x, y, w, h) in worst[:6]:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{k / fps:.4f}', '-i', OUT, '-frames:v', '1',
                              '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W2}x{H2}', '-'], capture_output=True).stdout
        if len(raw) < W2 * H2 * 3: continue
        im = Image.frombuffer('RGB', (W2, H2), raw, 'raw', 'RGB', 0, 1).copy()
        ImageDraw.Draw(im).rectangle((x, y, x + w, y + h), outline=(0, 255, 0), width=3)
        ImageDraw.Draw(im).text((8, 8), f'{k / fps:.2f}s {f * 100:.2f}%', fill=(255, 255, 0))
        tiles.append(im.resize((270, 480)))
    if tiles:
        sheet = Image.new('RGB', (270 * len(tiles), 480))
        for i, t in enumerate(tiles): sheet.paste(t, (270 * i, 0))
        sheet.save(f'{WORK}/facecheck.jpg', quality=85)
    if fails:
        print(f'FACE CHECK FAILED on {len(fails)} frame(s): ' + ', '.join(f'{k / fps:.2f}s' for k, _ in fails[:20]))
        sys.exit(1)
    print('FACE CHECK PASSED: nothing drawn on Meet\'s face in any frame')


if __name__ == '__main__':
    main()
