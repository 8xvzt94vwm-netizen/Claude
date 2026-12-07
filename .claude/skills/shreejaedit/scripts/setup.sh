#!/usr/bin/env bash
# Install everything the pipeline needs. Safe to re-run; skips what is already there.
set -e
need() { python3 -c "import $1" 2>/dev/null; }

command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; }
if ! ls /usr/share/fonts/truetype/noto/NotoColorEmoji.ttf >/dev/null 2>&1; then
  apt-get update -qq && apt-get install -y -qq fonts-noto-color-emoji
fi
need torch      || pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu
need torchaudio || pip install --quiet torchaudio --index-url https://download.pytorch.org/whl/cpu
need whisper    || pip install --quiet openai-whisper
need cv2        || pip install --quiet "opencv-python-headless<5"
python3 -c "import cv2; cv2.CascadeClassifier" 2>/dev/null || pip install --quiet --force-reinstall "opencv-python-headless<5"
need PIL        || pip install --quiet pillow
node -e "require('playwright')" 2>/dev/null || echo "NOTE: playwright is not importable from node; iCloud links need it (it is preinstalled in Claude cloud sessions)"

# Pre-fetch the models so the first run does not stall (Whisper medium ~1.5 GB, wav2vec2 ~360 MB)
python3 - <<'EOF'
import whisper, torchaudio
whisper.load_model('medium')
torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_model()
print('models ready')
EOF
echo "setup ok"
