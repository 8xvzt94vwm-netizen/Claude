#!/usr/bin/env bash
# Install everything the pipeline needs. Safe to re-run; skips what is already there.
set -e
need() { python3 -c "import $1" 2>/dev/null; }

command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; }
need torch      || pip install --quiet torch --index-url https://download.pytorch.org/whl/cpu
need torchaudio || pip install --quiet torchaudio --index-url https://download.pytorch.org/whl/cpu
need torchvision || pip install --quiet torchvision --index-url https://download.pytorch.org/whl/cpu
need whisper    || pip install --quiet openai-whisper
need cv2        || pip install --quiet "opencv-python-headless<5"
python3 -c "import cv2; cv2.CascadeClassifier" 2>/dev/null || pip install --quiet --force-reinstall "opencv-python-headless<5"
need PIL        || pip install --quiet pillow
node -e "require('playwright')" 2>/dev/null || echo "NOTE: playwright is not importable from node; iCloud links need it (it is preinstalled in Claude cloud sessions)"

# Pre-fetch the models so the first run does not stall
# (Whisper medium ~1.5 GB, wav2vec2 ~360 MB, DeepLabV3-MobileNetV3 person segmentation ~42 MB)
python3 - <<'EOF'
import whisper, torchaudio
from torchvision.models.segmentation import deeplabv3_mobilenet_v3_large, DeepLabV3_MobileNet_V3_Large_Weights
whisper.load_model('medium')
torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H.get_model()
deeplabv3_mobilenet_v3_large(weights=DeepLabV3_MobileNet_V3_Large_Weights.COCO_WITH_VOC_LABELS_V1)
print('models ready')
EOF
echo "setup ok"
