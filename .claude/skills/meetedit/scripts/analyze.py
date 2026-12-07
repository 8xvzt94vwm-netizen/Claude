#!/usr/bin/env python3
"""Step 1: analyse a source reel.

  analyze.py SOURCE.mp4 WORKDIR [--model medium] [--language en] [--skill-dir DIR]

Writes into WORKDIR:
  src.mp4           video normalised to 30 fps CFR, 9:16, SDR (no audio)
  audio16k.wav      mono 16 kHz speech track          db10ms.npy   loudness envelope (dB per 10 ms)
  transcript.json   Whisper output                     words.json   word timings [{text,s,e}] (wav2vec2-aligned for English)
  faces.json        face detections [[t,cx,cy,w],...]  analysis.json  summary (scenes, end card, series match)
  endcard_detected.png  if the source already ends on a static end card
Prints the numbered transcript to use when writing spec.json.
"""
import argparse, json, re, subprocess, sys, wave
from pathlib import Path
import numpy as np

FPS = 30
HERE = Path(__file__).resolve().parent


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, **kw)


def probe(path):
    out = run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', path],
              capture_output=True, text=True).stdout
    return json.loads(out)


# ------------------------------------------------------------------ normalise
def normalise(src, work):
    info = probe(src)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    w, h = int(v['width']), int(v['height'])
    rot = 0
    for sd in v.get('side_data_list', []) or []:
        if 'rotation' in sd: rot = int(sd['rotation'])
    if abs(rot) % 180 == 90: w, h = h, w
    sw = min(1080, w if w / h <= 9 / 16 + 0.01 else int(h * 9 / 16)) // 2 * 2
    sh = int(round(sw * 16 / 9)) // 2 * 2
    hdr = v.get('color_transfer') in ('arib-std-b67', 'smpte2084')
    cfr30 = v.get('r_frame_rate') == '30/1' and v.get('avg_frame_rate') == '30/1'
    exact = (w, h) == (sw, sh) and rot == 0
    dst = f'{work}/src.mp4'
    if cfr30 and exact and not hdr and v.get('codec_name') == 'h264' and v.get('pix_fmt') == 'yuv420p':
        run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:v:0', '-c', 'copy', '-an', dst])
        how = 'stream copy'
    else:
        vf = []
        if hdr:  # iPhone HLG / Dolby Vision -> SDR bt709
            vf.append('zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,'
                      'zscale=t=bt709:m=bt709:r=tv,format=yuv420p')
        vf += [f'scale={sw}:{sh}:force_original_aspect_ratio=increase:flags=lanczos', f'crop={sw}:{sh}',
               f'fps={FPS}', 'setsar=1', 'format=yuv420p']
        run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-map', '0:v:0', '-vf', ','.join(vf), '-c:v', 'libx264',
             '-preset', 'fast', '-crf', '10', '-an', dst])
        how = f're-encoded ({w}x{h} r={v.get("r_frame_rate")} hdr={hdr} rot={rot})'
    n = int(probe(dst)['streams'][0].get('nb_frames') or 0)
    if not n:
        n = int(run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                     'stream=nb_read_frames', '-of', 'csv=p=0', dst], capture_output=True, text=True).stdout.strip())
    return dict(src=dst, sw=sw, sh=sh, nframes=n, normalise=how, crop_warning=abs(w / h - 9 / 16) > 0.02)


# ------------------------------------------------------------------ audio
def audio(src, work):
    run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vn', '-ac', '1', '-ar', '16000', '-c:a', 'pcm_s16le',
         f'{work}/audio16k.wav'])
    wf = wave.open(f'{work}/audio16k.wav')
    a = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    hop = 160
    n = len(a) // hop
    rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1)) + 1e-9
    db = 20 * np.log10(rms)
    np.save(f'{work}/db10ms.npy', db)
    return a


# ------------------------------------------------------------------ transcription
def transcribe(work, model, language):
    import whisper
    m = whisper.load_model(model)
    kw = dict(word_timestamps=True, verbose=False, condition_on_previous_text=False)
    if language: kw['language'] = language
    r = m.transcribe(f'{work}/audio16k.wav', **kw)
    json.dump(r, open(f'{work}/transcript.json', 'w'), ensure_ascii=False, indent=1)
    return r


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen ' \
       'seventeen eighteen nineteen'.split()
TENS = 'x x twenty thirty forty fifty sixty seventy eighty ninety'.split()


def num2words(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ('' if n % 10 == 0 else ' ' + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + ' hundred' + ('' if n % 100 == 0 else ' ' + num2words(n % 100))
    if 1100 <= n < 2100 and n % 100:  # years
        return num2words(n // 100) + ' ' + num2words(n % 100)
    return num2words(n // 1000) + ' thousand' + ('' if n % 1000 == 0 else ' ' + num2words(n % 1000))


def norm_for_ctc(t):
    t = t.strip().replace('-', ' ').replace('%', ' percent')
    t = re.sub(r'\d+', lambda m: ' ' + num2words(int(m.group())) + ' ' if len(m.group()) < 5 else m.group(), t)
    t = re.sub(r"[^A-Za-z' ]", '', t.replace('’', "'")).upper()
    return re.sub(r'\s+', '|', t.strip())


def ctc_viterbi(logp, tgt, blank=0):
    T = logp.shape[0]
    L = len(tgt); S = 2 * L + 1
    ext = np.full(S, blank); ext[1::2] = tgt
    if T < L: return None
    NEG = -1e30
    dp = np.full(S, NEG); dp[0] = logp[0, blank]; dp[1] = logp[0, ext[1]]
    bp = np.zeros((T, S), np.int8)
    allow2 = np.zeros(S, bool); allow2[2:] = (ext[2:] != blank) & (ext[2:] != ext[:-2])
    for t in range(1, T):
        a1 = np.concatenate([[NEG], dp[:-1]])
        a2 = np.where(allow2, np.concatenate([[NEG, NEG], dp[:-2]]), NEG)
        st = np.stack([dp, a1, a2])
        bp[t] = st.argmax(0); dp = st.max(0) + logp[t, ext]
    s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
    path = np.empty(T, int)
    for t in range(T - 1, -1, -1):
        path[t] = s; s -= int(bp[t, s])
    return path


def align(audio16k, tr):
    """Refine Whisper's word times with wav2vec2 CTC forced alignment (English only)."""
    import torch, torchaudio
    SR = 16000
    bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
    model = bundle.get_model().eval()
    labels = bundle.get_labels()
    lab = {c: i for i, c in enumerate(labels)}
    audio = torch.from_numpy(audio16k)
    out = []
    for seg in tr['segments']:
        ws = seg.get('words') or []
        if not ws: continue
        a0 = max(0.0, ws[0]['start'] - 0.6); a1 = min(len(audio) / SR, ws[-1]['end'] + 0.6)
        chunk = audio[int(a0 * SR):int(a1 * SR)].unsqueeze(0)
        with torch.inference_mode():
            em, _ = model(chunk)
            em = torch.log_softmax(em, dim=-1)[0].numpy()
        spf = chunk.shape[1] / em.shape[0] / SR
        toks = [norm_for_ctc(x['word']) for x in ws]
        seq, owner = [], []  # character label ids and the word index each belongs to
        for wi, tk in enumerate(toks):
            if not tk: continue
            if seq: seq.append(lab['|']); owner.append(-1)
            for ch in tk:
                seq.append(lab[ch]); owner.append(wi)
        path = ctc_viterbi(em, seq) if seq else None
        span = {}
        if path is not None:
            for f, s in enumerate(path):
                if s % 2 == 1:
                    wi = owner[(s - 1) // 2]
                    if wi >= 0:
                        a, b = span.get(wi, (f, f + 1)); span[wi] = (min(a, f), max(b, f + 1))
        for wi, x in enumerate(ws):
            if wi in span:
                s, e = a0 + span[wi][0] * spf, a0 + span[wi][1] * spf
            else:
                s, e = x['start'], x['end']
            out.append(dict(text=x['word'].strip(), s=round(s, 3), e=round(e, 3)))
    return out


# ------------------------------------------------------------------ scenes, faces, end card
def scenes(src, nframes, thr=0.3):
    err = subprocess.run(['ffmpeg', '-hide_banner', '-i', src, '-vf', f"select='gt(scene,{thr})',metadata=print",
                          '-an', '-f', 'null', '-'], capture_output=True, text=True).stderr
    ts = [float(x) for x in re.findall(r'pts_time:([0-9.]+)', err)]
    cuts = []
    for t in ts:
        f = int(round(t * FPS))
        if 0 < f < nframes and (not cuts or f - cuts[-1] >= 12): cuts.append(f)
    return cuts


def faces(src, sw):
    import cv2
    v = cv2.VideoCapture(src)
    casc = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    k = sw / 720
    raw, fi = [], 0
    while True:
        ok, fr = v.read()
        if not ok: break
        if fi % 3 == 0:
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            if k != 1: g = cv2.resize(g, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA)
            fs = casc.detectMultiScale(g, 1.1, 6, minSize=(50, 50))
            if len(fs):
                x, y, w, h = max(fs, key=lambda f: f[2] * f[3])
                raw.append([fi / FPS, (x + w / 2) * k, (y + h / 2) * k, w * k])
        fi += 1
    return raw


def grab(src, frame, path):
    run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{frame / FPS:.3f}', '-i', src, '-frames:v', '1', path])


def thumb(path):
    from PIL import Image
    return np.asarray(Image.open(path).convert('L').resize((72, 128), Image.BILINEAR), dtype=np.float32)


def detect_endcard(src, work, cuts, nframes, words):
    """The source's last scene counts as an end card if nobody speaks in it and it is (nearly) static."""
    if not cuts: return None
    a = cuts[-1]
    if nframes - a < 9: return None
    if any(w['e'] > a / FPS + 0.15 for w in words): return None
    grab(src, a + (nframes - a) // 4, f'{work}/_ec1.png')
    grab(src, nframes - 3, f'{work}/_ec2.png')
    motion = float(np.abs(thumb(f'{work}/_ec1.png') - thumb(f'{work}/_ec2.png')).mean())
    if motion > 6: return None
    grab(src, (a + nframes) // 2, f'{work}/endcard_detected.png')
    return dict(start=a, end=nframes, motion=round(motion, 2), image=f'{work}/endcard_detected.png')


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('source'); ap.add_argument('work')
    ap.add_argument('--model', default='medium')
    ap.add_argument('--language', default=None, help='force a Whisper language code, e.g. en, hi')
    ap.add_argument('--skill-dir', default=str(HERE.parent))
    ap.add_argument('--reuse', action='store_true', help='reuse src.mp4/transcript.json already in WORKDIR')
    a = ap.parse_args()
    work = a.work
    Path(work).mkdir(parents=True, exist_ok=True)

    print('[1/6] normalising video', flush=True)
    if a.reuse and Path(f'{work}/analysis.json').exists():
        o = json.load(open(f'{work}/analysis.json'))
        nv = dict(src=o['src'], sw=o['sw'], sh=o['sh'], nframes=o['nframes'], normalise='reused', crop_warning=False)
    else:
        nv = normalise(a.source, work)
    print('      ', nv['normalise'], f"{nv['sw']}x{nv['sh']}", nv['nframes'], 'frames')
    if nv['crop_warning']: print('      WARNING: source is not 9:16, it was centre-cropped')

    print('[2/6] audio + loudness envelope', flush=True)
    a16 = audio(a.source, work)

    print(f'[3/6] transcribing (whisper {a.model})', flush=True)
    if a.reuse and Path(f'{work}/transcript.json').exists():
        tr = json.load(open(f'{work}/transcript.json'))
    else:
        tr = transcribe(work, a.model, a.language)
    lang = tr.get('language')

    print('[4/6] word alignment', flush=True)
    words = None
    if lang == 'en':
        try:
            words = align(a16, tr)
        except Exception as ex:
            print('      wav2vec2 alignment failed, using Whisper timings:', ex)
    if words is None:
        words = [dict(text=x['word'].strip(), s=round(x['start'], 3), e=round(x['end'], 3))
                 for s in tr['segments'] for x in s.get('words', [])]
    json.dump(words, open(f'{work}/words.json', 'w'), ensure_ascii=False, indent=1)

    print('[5/6] scenes + faces', flush=True)
    cuts = scenes(nv['src'], nv['nframes'])
    fr = faces(nv['src'], nv['sw'])
    json.dump(fr, open(f'{work}/faces.json', 'w'))

    print('[6/6] end card', flush=True)
    ec = detect_endcard(nv['src'], work, cuts, nv['nframes'], words)
    match = None
    if ec:
        sys.path.insert(0, str(HERE))
        import series
        res = series.match_image(a.skill_dir, ec['image'])
        if res:
            d, s = res[0]
            match = dict(slug=s['slug'], name=s['name'], dist=round(d, 1), same=d < 6)

    an = dict(source=str(Path(a.source).resolve()), src=nv['src'], fps=FPS, sw=nv['sw'], sh=nv['sh'],
              nframes=nv['nframes'], duration=round(nv['nframes'] / FPS, 3), language=lang, scenes=cuts,
              endcard=ec, endcard_match=match)
    json.dump(an, open(f'{work}/analysis.json', 'w'), indent=1)

    # ---------- report
    print('\n================ ANALYSIS ================')
    print(f"duration {an['duration']}s  language {lang}  shots start at (s): "
          + ', '.join(['0.00'] + [f'{c / FPS:.2f}' for c in cuts]))
    if ec:
        print(f"end card in source: {ec['start'] / FPS:.2f}-{ec['end'] / FPS:.2f}s (static, no speech) -> {ec['image']}")
        if match:
            print(f"  closest registered series: {match['name']} (distance {match['dist']}) -> "
                  f"{'SAME end card' if match['same'] else 'NOT a registered end card'}")
    else:
        print('no end card detected in source')
    print('\nwords  (index  shot  start-end  text)   -- refer to words in spec.json by text (+occ for repeats)')
    from common import merge_words, norm_word
    words = merge_words(words, 's', 'e')
    seen = {}
    for i, w in enumerate(words):
        n = norm_word(w['text'])
        occ = seen.get(n, 0); seen[n] = occ + 1
        shot = sum(1 for c in cuts if w['s'] * FPS >= c)
        print(f"{i:4d}  s{shot}  {w['s']:6.2f}-{w['e']:6.2f}  {w['text']}{f'  (occ {occ})' if occ else ''}")
    print('\nfull text:', ' '.join(w['text'] for w in words))


if __name__ == '__main__':
    main()
