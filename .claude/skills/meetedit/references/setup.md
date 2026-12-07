# Setup and troubleshooting

## Dependencies (`scripts/setup.sh` installs them)

- ffmpeg/ffprobe with the zscale and tonemap filters (Ubuntu's ffmpeg has them; they're needed for iPhone HDR clips).
- Python 3:
  - torch and torchaudio (CPU wheels from download.pytorch.org)
  - openai-whisper
  - `opencv-python-headless<5` (OpenCV 5 dropped `CascadeClassifier`)
  - pillow and numpy
- The Noto Color Emoji font (`apt install fonts-noto-color-emoji`).
- Node with Playwright and Chromium, for iCloud links only (`fetch_icloud.js` for Photos shares, `fetch_icloud_drive.js` for Drive links). Both are preinstalled in Claude cloud sessions. Don't reinstall Playwright there.
- **Models:** Whisper medium (~1.5 GB, cached in `~/.cache/whisper`) and wav2vec2 base 960h (~360 MB, in `~/.cache/torch/hub`). `setup.sh` pre-downloads them.

## Network hosts (Claude cloud environment allowlist)

| Purpose | Hosts |
|---|---|
| iCloud share page | `share.icloud.com`, `www.icloud.com`, `setup.icloud.com` |
| iCloud metadata | `ckdatabasews.icloud.com` and a partition host such as `p198-ckdatabasews.icloud.com` (the number varies by account; check the proxy refusal message for the exact name) |
| iCloud file download | `cvws.icloud-content.com`, `cvws-h2.icloud-content.com` |
| iCloud Drive links (`icloud.com/iclouddrive/...`) | `drive.icloud.com` and a partition host such as `p198-docws.icloud.com` |
| Whisper model | `openaipublic.azureedge.net` |
| torch wheels, wav2vec2 model | `download.pytorch.org`, `download-r2.pytorch.org` |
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
| Emoji show as empty boxes | The emoji font is missing. Run `setup.sh`. |
| A punch-in crops something important at the start of a shot | `plan.py ... --wide-entry <shot>` (or `--wide-shots <shot>` for the whole shot). |
| A cut feels too tight | Pause targets live in `plan.py`. Change them only if the user wants the house rhythm changed for every episode. |
| Artifact asset upload fails | Assets are capped at 20 MiB. Make a 2-pass x264 copy (about 3.5 Mbit/s for 40 s). |
