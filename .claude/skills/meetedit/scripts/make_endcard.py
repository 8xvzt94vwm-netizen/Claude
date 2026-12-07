#!/usr/bin/env python3
"""Design a series end card in Dr Meet Desai's style (1080x1920 PNG).

  make_endcard.py OUT.png --title "Daily Habits" [--kicker "A gut health series"] [--cta "Follow for the next habit"]
                  [--name "Dr Meet Desai"]

The last word of the title is set in coral italic. Run it ONCE per series, then register the PNG with
series.py: after that the image is fixed and every episode of the series ends on it.
"""
import argparse, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

FONTS = Path(__file__).resolve().parent.parent / 'assets' / 'fonts'
SLATE = (15, 28, 32); SLATE_T = (30, 50, 56); CREAM = (250, 243, 232); CORAL = (219, 142, 94); CORAL_L = (240, 182, 142)
W, H = 1080, 1920


def F(n, s): return ImageFont.truetype(str(FONTS / n), s)


def spaced(d, cx, y, text, font, fill, track):
    w = font.getlength(text) + track * (len(text) - 1)
    x = cx - w / 2
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill, anchor='ls'); x += font.getlength(ch) + track


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--title', required=True)
    ap.add_argument('--kicker', default=''); ap.add_argument('--cta', default='Follow for the next episode')
    ap.add_argument('--name', default='Dr Meet Desai')
    a = ap.parse_args()

    # vertical slate gradient with a soft glow behind the title
    y = np.linspace(0, 1, H)[:, None]
    base = (np.array(SLATE_T) * (1 - y) + np.array(SLATE) * y)[:, None, :].repeat(W, 1)
    yy, xx = np.mgrid[0:H, 0:W]
    glow = np.exp(-(((xx - W / 2) / 520) ** 2 + ((yy - 880) / 520) ** 2))[..., None]
    img = np.clip(base + glow * np.array([40, 28, 18]), 0, 255).astype(np.uint8)
    im = Image.fromarray(img, 'RGB').convert('RGBA')
    d = ImageDraw.Draw(im)

    # concentric coral arcs (echo of the reference edit's ring motif)
    arcs = Image.new('RGBA', (W * 2, H * 2), (0, 0, 0, 0)); ad = ImageDraw.Draw(arcs)
    for i, r in enumerate((300, 360, 420)):
        ad.arc((2 * (W - 40) - 2 * r, 2 * 1560 - 2 * r, 2 * (W - 40) + 2 * r, 2 * 1560 + 2 * r), 150, 260,
               fill=CORAL + (120 - 30 * i,), width=6)
        ad.arc((2 * 40 - 2 * r, 2 * 330 - 2 * r, 2 * 40 + 2 * r, 2 * 330 + 2 * r), -30, 80,
               fill=CORAL + (90 - 25 * i,), width=6)
    im.alpha_composite(arcs.resize((W, H), Image.LANCZOS))

    # name
    d.rectangle((W / 2 - 22, 610, W / 2 + 22, 613), fill=CORAL)
    spaced(d, W / 2, 580, a.name.upper(), F('libre-baskerville-400-normal.ttf', 34), CREAM, 6)

    # title: all words cream bold, the last word coral italic; wrap to <= 2 lines
    words = a.title.split()
    size = 150
    def fw(i, s): return F('libre-baskerville-700-italic.ttf' if i == len(words) - 1 else 'libre-baskerville-700-normal.ttf', s)
    def width(ws, s): return sum(fw(i, s).getlength(w) for i, w in ws) + 0.25 * s * (len(ws) - 1)
    idx = list(enumerate(words))
    lines = [idx] if len(words) == 1 else [idx[:max(1, len(words) - 1)], idx[max(1, len(words) - 1):]]
    while size > 70 and max(width(l, size) for l in lines) > 940: size -= 6
    y0 = 860 - (len(lines) - 1) * size * 0.6
    for li, ln in enumerate(lines):
        x = W / 2 - width(ln, size) / 2; by = y0 + li * size * 1.15
        for i, w in ln:
            d.text((x, by), w, font=fw(i, size), fill=CORAL if i == len(words) - 1 else CREAM, anchor='ls')
            x += fw(i, size).getlength(w) + 0.25 * size
    rule_y = y0 + (len(lines) - 1) * size * 1.15 + 70
    d.rectangle((W / 2 - 160, rule_y, W / 2 + 160, rule_y + 5), fill=CORAL)
    if a.kicker:
        d.text((W / 2, rule_y + 90), a.kicker, font=F('libre-baskerville-400-italic.ttf', 46), fill=CORAL_L, anchor='ms')

    # call to action pill
    f = F('libre-baskerville-700-normal.ttf', 40)
    tw = f.getlength(a.cta); pw, ph = int(tw + 110), 96
    py = 1420
    d.rounded_rectangle((W / 2 - pw / 2, py, W / 2 + pw / 2, py + ph), ph // 2, outline=CORAL, width=4)
    d.text((W / 2, py + ph / 2 + 14), a.cta, font=f, fill=CREAM, anchor='ms')

    im.convert('RGB').save(a.out)
    print(a.out)


if __name__ == '__main__':
    main()
