#!/usr/bin/env python3
"""Step 4: render the re-cut base video in Meet's own look, plus the voice track.

  base.py WORKDIR

Reads plan.json; writes
  base.mp4       1080x1920 video only: his natural picture (a light clean-up, no film effects), static frames,
                 hard cuts, the held last frame if the plan asks for one
  framing.json   per output frame [x0, y0, cw, ch, 0]: the source crop; gfx.py uses it to track Meet's face on
                 every frame (the face keep-out zone). Also says whether the source already has his gradient.
  voice.npy      48 kHz stereo float32 voice track
Framing: each clip is a static crop with his face centred and its centre at 33% of the height (as in his reels).
When the original is sharper than 1080x1920 (e.g. 1440x2560) the crop is taken from it, so reframing and
punch-ins stay sharp. Light: his face is brought gently towards the brightness of his reels (face luma ~108),
per clip, so shots match across cuts (a midtone curve; highlights such as a white shirt or desk are kept).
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
FACE_Y = 0.33          # his face centre sits a third of the way down the frame
FACE_LUMA = 108.0      # median face brightness in his reels
EXPOSURE_LIM = (-0.3, 1.0)      # face light: at most about one stop up, a third down


def probe_video(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                          'stream=width,height,r_frame_rate,color_transfer:stream_side_data=rotation', '-of', 'json',
                          path], capture_output=True, text=True).stdout
    v = json.loads(out)['streams'][0]
    rot = 0
    for sd in v.get('side_data_list', []) or []:
        if 'rotation' in sd: rot = int(sd['rotation'])
    return v, rot


def hires_source(plan, burned):
    """(path, vf, scale) to decode the sharper original instead of the 1080 working copy, or None."""
    if burned: return None
    try:
        v, rot = probe_video(plan['source'])
    except Exception:
        return None
    w, h = int(v['width']), int(v['height'])
    if rot % 360 or v.get('color_transfer') in ('arib-std-b67', 'smpte2084'): return None
    if abs(w / h - 9 / 16) > 0.01 or w <= plan['sw'] * 1.05: return None
    hw = min(w, 2 * plan['sw']) // 2 * 2
    hh = int(round(hw * 16 / 9)) // 2 * 2
    vf = (f'scale={hw}:{hh}:force_original_aspect_ratio=increase:flags=lanczos,crop={hw}:{hh},'
          f"fps={plan['fps']},setsar=1,format=yuv420p")
    return plan['source'], vf, hw / plan['sw']


def face_luma(src, t, face, sw, sh):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{t:.3f}', '-i', src, '-frames:v', '1', '-vf', GRADE,
                          '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], capture_output=True).stdout
    if len(raw) < sw * sh: return None
    g = np.frombuffer(raw[:sw * sh], np.uint8).reshape(sh, sw)
    _, cx, cy, fw = face
    x0, x1 = int(max(0, cx - 0.22 * fw)), int(min(sw, cx + 0.22 * fw))
    y0, y1 = int(max(0, cy - 0.15 * fw)), int(min(sh, cy + 0.25 * fw))
    if x1 - x0 < 10 or y1 - y0 < 10: return None
    return float(np.median(g[y0:y1, x0:x1]))


def light_luts(plan, faces, burned):
    """Per clip: a tone curve that brings his face towards FACE_LUMA (clips left out stay as filmed).

    Measured per clip, applied per shot: the light is the same through a shot (only his head turns), so one
    curve per shot keeps the brightness steady across the jump cuts inside it.
    """
    out = {}
    if burned: return out, []
    FPS, SW, SH = plan['fps'], plan['sw'], plan['sh']
    mn = 95 * SW / 720
    report = []
    x = np.arange(256, dtype=np.float32) / 255
    per_shot = {}
    for i, c in enumerate(plan['clips']):
        if c.get('freeze'): continue
        for u in (0.25, 0.5, 0.75):
            t = (c['src0'] + u * (c['src1'] - c['src0'])) / FPS
            # only boxes on the face this clip is framed on (false boxes on paintings, trophies are skipped)
            near = [d for d in faces if abs(d[0] - t) < 0.3 and d[3] > mn
                    and np.hypot(d[1] - c['fx'], d[2] - c['fy']) < 0.35 * d[3]]
            if not near: continue
            l = face_luma(plan['src'], t, min(near, key=lambda d: abs(d[0] - t)), SW, SH)
            if l: per_shot.setdefault(c['shot'], []).append(l)
    for shot, ls in sorted(per_shot.items()):
        L = float(np.median(ls))
        if abs(L - FACE_LUMA) < 4: continue
        # exposure-style curve y = (1+a)x / (1+ax): lifts (or lowers) the midtones like a camera exposure change,
        # keeps black at black and rolls highlights off, so a dim face comes up without milky blacks or a
        # blown-out window. Aim 80% of the way to his reels' face brightness, at most about one stop.
        xL, xT = L / 255, (L + 0.8 * (FACE_LUMA - L)) / 255
        a_ = float(np.clip((xT - xL) / (xL * (1 - xT)), *EXPOSURE_LIM))
        lut = np.clip(255 * (1 + a_) * x / (1 + a_ * x) + 0.5, 0, 255).astype(np.uint8)
        report.append(f'shot {shot} {L:.0f}->{255 * (1 + a_) * xL / (1 + a_ * xL):.0f}')
        for i, c in enumerate(plan['clips']):
            if c['shot'] == shot and not c.get('freeze'): out[i] = lut
    return out, report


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
        x0 = min(max(c['fx'] - c.get('xpos', 0.5) * cw, 0), SW - cw)
        y0 = min(max(c['fy'] - FACE_Y * ch, 0), SH - ch)
        framing.append([round(x0, 3), round(y0, 3), round(cw, 3), round(ch, 3), 0.0])
    json.dump(dict(frames=framing, clips=clips, gradient_baked=baked), open(f'{WORK}/framing.json', 'w'))

    faces = json.load(open(f'{WORK}/faces.json'))
    luts, lrep = light_luts(plan, faces, burned)
    if lrep: print('light: face brightness per shot ' + ', '.join(lrep) + f' (his reels ~{FACE_LUMA:.0f})')
    hi = hires_source(plan, burned)
    src_path, R = plan['src'], 1.0
    vf = 'null' if burned else GRADE         # an edited export is already graded
    if hi:
        src_path, vf0, R = hi
        vf = vf0 + ',' + GRADE
        print(f'framing from the full-resolution original ({R:.2f}x the working copy)')
    DW, DH = int(round(SW * R)) // 2 * 2 if hi else SW, int(round(SH * R)) // 2 * 2 if hi else SH
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src_path, '-vf', vf,
                            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '12',
                            '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709',
                            '-color_trc', 'bt709', f'{WORK}/base.mp4'], stdin=subprocess.PIPE)
    fsize = DW * DH * 3
    state = dict(idx=-1, img=None)

    def get_src(i):
        while state['idx'] < i:
            buf = dec.stdout.read(fsize)
            if len(buf) < fsize: break
            state['idx'] += 1
            if state['idx'] < i: continue          # frames cut out of the edit need no clean-up
            arr = np.frombuffer(buf, np.uint8).reshape(DH, DW, 3)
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
        f = np.asarray(img.resize((W, H), Image.LANCZOS, box=(x0 * R, y0 * R, (x0 + cw) * R, (y0 + ch) * R)))
        ci = clips.index(c) if not c.get('freeze') else clips.index(c) - 1
        if ci in luts: f = cv2.LUT(f, luts[ci])
        f = f.astype(np.float32)
        if c['zoom'] > R * 1.02:     # upscaled: a little softer, give back some crispness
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
    n_punch = sum(1 for c in clips if c.get('punch', c['zoom'] > 1.0) and not c.get('freeze'))
    print(f'base.mp4 {total / FPS:.2f}s ({len(clips)} clips, {n_punch} punched in), voice {len(voice) / SR:.2f}s')


if __name__ == '__main__':
    main()
