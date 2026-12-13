# Setup and troubleshooting

## Dependencies (`scripts/setup.sh` installs them)

- ffmpeg/ffprobe with the zscale and tonemap filters (Ubuntu's ffmpeg has them; they're needed for iPhone HDR clips).
- Python 3:
  - torch, torchaudio and torchvision (CPU wheels from download.pytorch.org); torchvision runs the person
    matte used when cleaning burned-in graphics out of an already-edited source
  - openai-whisper
  - `opencv-python-headless<5` (OpenCV 5 dropped `CascadeClassifier`)
  - pillow and numpy
- npm, once, for the full Fluent 3D emoji set (`@lobehub/fluent-emoji-3d@1.1.0`, MIT, about 40 MB), cached in
  `~/.cache/meetedit/fluent-emoji-3d` (or `$MEETEDIT_CACHE`). The 87 bundled illustrations work without it.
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
| pip / apt / npm (incl. the 3D emoji package) | package registries (allowed by default) |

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
| He looks small in the frame, lots of empty desk | Re-run `plan.py ... --zoom 1.15` (about 340 ÷ his face width in px), then `base.py`. |
| One shot is badly framed or the name tag vanishes in it | A false face box (painting, trophy) or a hand over his face. Re-run `plan.py` with `--shot-frame SHOT:ZOOM:CX,CY,FW:XPOS` (his real face from a frame), then `base.py`. |
| Subtitle cues of one or two words | Fixed: long sentences split into near-equal cues. Re-run `gfx.py --dry` to rewrite the SRT. |
| Hindi text shows as boxes or broken letters | Pillow needs libraqm for Devanagari shaping: `python3 -c "from PIL import features; print(features.check('raqm'))"` must print True (`pip install --upgrade pillow` brings it). |
| `word 'x' not found` with a Hindi transcript | Use the Devanagari word exactly as `analyze.py` printed it, or a `{"t": seconds}` reference. |
| Hindi transcript is garbage or repeats one word | Re-run `analyze.py` (chunked decoding is automatic for Hindi). Fix what is still misheard with `retext.py` and a `corrected.txt`. |
| Block moved down or erased for a moment, face box jumps to his hands or knees | Fixed in `common.py`: a short run of boxes far from good detections on both sides is dropped. If one remains, check `faces.json` around that time. |
| Odd words in the SRT | Add `"fixes": {"misheard": "correct"}` to the spec. On-screen text is what you write in the blocks. |
| `illustration {...} not found` | Use a bundled name (`references/graphics-spec.md` lists them), or run `setup.sh` so any `emoji` resolves from the full 3D set. |
| `block N "..." is on screen only 0.4s` | Two `in` times are too close: merge the blocks or move one. |
| `block N: moved down Npx to stay below Meet's face` | Not an error: he leaned down and the guard moved the block. If it says "still Npx short", that block gets partly erased near his face; use fewer lines there. |
| `SPEC ERROR: word 'x' occ N not found` | Check the word list printed by `analyze.py`. Repeated words need `occ`, and numbers appear as digits ("3", not "three") when Whisper wrote digits. |
| Colours look washed out | The source was HDR. `analyze.py` tone-maps HLG/PQ automatically; check that the log says `hdr=True`. |
| `No module named torchvision` | Run `setup.sh` (CPU wheel from download.pytorch.org). |
| `FACE GUARD FAILED` / `FACE CHECK FAILED` | Never deliver. Look at `facecheck.jpg`, find the block on screen at those times, and fix the spec; if the face track was wrong (a second face, a turned head), report it. |
| Old captions, illustrations or a name tag show through | The source is one of his finished reels, not raw footage: re-run `plan.py --burned-in 0.52` and `base.py`. Faint ghosts that remain usually sit under the new blocks; if one shows in a gap, move a block's `in` to cover it or ask for the raw export. |
| The gradient looks doubled (very dark bottom) | `base.py` decides from the bottom rows whether his gradient is already baked in (`framing.json: gradient_baked`). If it guessed wrong, check `base.log`. |
| A cut feels too tight | Pause targets live in `plan.py`. Change them only if the user wants the house rhythm changed for every episode. |
| Artifact asset upload fails | Assets are capped at 20 MiB. Make a 2-pass x264 copy (about 3.5 Mbit/s for 40 s). |
