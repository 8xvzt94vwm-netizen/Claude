"""Person segmentation (Meet vs. everything else), used to keep his hands when cleaning burned-in graphics.

DeepLabV3 MobileNetV3 (torchvision, COCO/VOC 'person' class) at 360x640, refined to full resolution with a guided
filter so hair and shoulder edges follow the picture. Results are cached per frame in WORKDIR/seg/.
"""
import os
import numpy as np
import cv2

_MODEL = None


def _model():
    global _MODEL
    if _MODEL is None:
        import torch
        from torchvision.models.segmentation import (deeplabv3_mobilenet_v3_large,
                                                     DeepLabV3_MobileNet_V3_Large_Weights)
        torch.set_num_threads(max(1, min(8, os.cpu_count() or 1)))
        _MODEL = deeplabv3_mobilenet_v3_large(
            weights=DeepLabV3_MobileNet_V3_Large_Weights.COCO_WITH_VOC_LABELS_V1).eval()
    return _MODEL


MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def person_prob_lowres(rgb):
    """rgb: HxWx3 uint8 -> float32 640x360 probability of 'person'."""
    import torch
    x = cv2.resize(rgb, (360, 640), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    x = (x - MEAN) / STD
    t = torch.from_numpy(np.ascontiguousarray(x.transpose(2, 0, 1)))[None]
    with torch.no_grad():
        o = _model()(t)['out'][0]
    return torch.softmax(o, 0)[15].numpy().astype(np.float32)


def _guided(I, p, r, eps):
    mI = cv2.boxFilter(I, -1, (r, r)); mp = cv2.boxFilter(p, -1, (r, r))
    cIp = cv2.boxFilter(I * p, -1, (r, r)) - mI * mp
    vI = cv2.boxFilter(I * I, -1, (r, r)) - mI * mI
    a = cIp / (vI + eps); b = mp - a * mI
    return cv2.boxFilter(a, -1, (r, r)) * I + cv2.boxFilter(b, -1, (r, r))


def refine(rgb, low):
    """Upsample a 640x360 probability to the frame size with a guided filter (edges follow the image)."""
    H, W = rgb.shape[:2]
    g = cv2.cvtColor(cv2.resize(rgb, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY)
    g = g.astype(np.float32) / 255.0
    p = cv2.resize(low, (W // 2, H // 2), interpolation=cv2.INTER_LINEAR)
    q = _guided(g, p, 9, 1e-3)
    q = np.clip((q - 0.5) * 1.6 + 0.5, 0, 1)          # firm up the matte without hardening hair
    return cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)


class Segmenter:
    """mask(k, rgb, reset) -> float32 HxW person matte for output frame k (cached; EMA-smoothed within a clip)."""

    def __init__(self, work):
        self.dir = os.path.join(work, 'seg'); os.makedirs(self.dir, exist_ok=True)
        self.prev = None; self.prev_k = None

    def low(self, k, rgb):
        p = os.path.join(self.dir, f'{k:05d}.npz')
        if os.path.exists(p):
            return np.load(p)['m'].astype(np.float32) / 255.0
        m = person_prob_lowres(rgb)
        np.savez_compressed(p, m=(m * 255).astype(np.uint8))
        return m

    def mask(self, k, rgb, reset=False):
        m = self.low(k, rgb)
        if not reset and self.prev is not None and self.prev_k == k - 1:
            m = 0.6 * m + 0.4 * self.prev
        self.prev, self.prev_k = m, k
        return refine(rgb, m)
