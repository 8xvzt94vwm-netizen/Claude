# Setup and troubleshooting

## Dependencies (`scripts/setup.sh` installs them)

- ffmpeg/ffprobe with the zscale and tonemap filters (Ubuntu's ffmpeg has them; they're needed for iPhone HDR clips).
- Python 3:
  - torch, torchaudio and torchvision (CPU wheels from download.pytorch.org); torchvision runs the person
    segmentation behind the depth titles
  - openai-whisper
  - `opencv-python-headless<5` (OpenCV 5 dropped `CascadeClassifier`)
  - pillow and numpy
- Node with Playwright and Chromium, for iCloud links only (`fetch_icloud.js` for Photos shares, `fetch_icloud_drive.js` for Drive links). Both are preinstalled in Claude cloud sessions. Don't reinstall Playwright there.
- **Models:** Whisper medium (~1.5 GB, cached in `~/.cache/whisper`), wav2vec2 base 960h (~360 MB) and
  DeepLabV3-MobileNetV3 (~42 MB), both in `~/.cache/torch/hub`. `setup.sh` pre-downloads them.

## Network hosts (Claude cloud environment allowlist)

| Purpose | Hosts |
|---|---|
| iCloud share page | `share.icloud.com`, `www.icloud.com`, `setup.icloud.com` |
| iCloud metadata | `ckdatabasews.icloud.com` and a partition host such as `p198-ckdatabasews.icloud.com` (the number varies by account; check the proxy refusal message for the exact name) |
| iCloud file download | `cvws.icloud-content.com`, `cvws-h2.icloud-content.com` |
| iCloud Drive links (`icloud.com/iclouddrive/...`) | `drive.icloud.com` and a partition host such as `p198-docws.icloud.com` |
| Whisper model | `openaipublic.azureedge.net` |
| torch wheels, wav2vec2 and segmentation models | `download.pytorch.org`, `download-r2.pytorch.org` |
| pip / apt / npm | package registries (allowed by default) |

When a request is refused by the proxy, the `[agent-proxy]` lines in the command output name the host.
Ask for exactly that host with the environment tools. Never route around a block, for example by calling
iCloud's CloudKit API directly with made-up headers.

## Common problems

| Symptom | Fix |
|---|---|
| `fetch_icloud.js` / `fetch_icloud_drive.js`: "No Download button found" | The link expired, is private, or the page is still loading behind a blocked host. Look at `icloud_page.png` in the output folder, or ask the user to re-share or upload the file. |
| Download is a `.zip` | `python3 -I -m zipfile -e file.zip outdir/`, then pick the video. |
| `cv2` has no `CascadeClassifier` | `pip install --force-reinstall "opencv-python-headless<5"` |
| Whisper words drift by ~0.3 s | That's normal for Whisper alone. wav2vec2 alignment fixes it for English. If alignment failed (the log says so), check that torchaudio is installed. |
| Odd words in captions | Add `captions.fixes` in the spec. |
| `SPEC ERROR: word 'x' occ N not found` | Check the word list printed by `analyze.py`. Repeated words need `occ`, and numbers appear as digits ("3", not "three") when Whisper wrote digits. |
| Colours look washed out | The source was HDR. `analyze.py` tone-maps HLG/PQ automatically; check that the log says `hdr=True`. |
| `No module named torchvision` | Run `setup.sh` (CPU wheel from download.pytorch.org). |
| A depth title shows through Meet's hair or shoulder edge | The person matte missed there (busy background, motion blur). Move the masthead to a calmer moment or shorter word; the face itself is always protected by the face ellipse. |
| `spec error: ... needs Npx but only Mpx are free` | That front element doesn't fit between his face and the captions in that moment (often a close shot). Shorten it, use fewer rows, or move it. |
| `FACE GUARD FAILED` / `FACE CHECK FAILED` | Never deliver. Look at `facecheck.jpg`, find the element on screen at those times, and fix the spec; if the face track was wrong (a second face, a turned head), report it. |
| Old captions or a name tag show through | The source is an edit, not raw footage: re-run `plan.py --burned-in <fraction>` and `base.py`. |
| A close frame crops something important at the start of a shot | `plan.py ... --wide-entry <shot>` (or `--wide-shots <shot>` for the whole shot). |
| A cut feels too tight | Pause targets live in `plan.py`. Change them only if the user wants the house rhythm changed for every episode. |
| Artifact asset upload fails | Assets are capped at 20 MiB. Make a 2-pass x264 copy (about 3.5 Mbit/s for 40 s). |
