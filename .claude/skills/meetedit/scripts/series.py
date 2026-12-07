#!/usr/bin/env python3
"""Series registry: every series has one fixed end-card image that closes every episode.

  series.py list
  series.py match "<what the user typed>"          -> prints the slug, or NONE
  series.py match-image <frame.png>                -> closest registered end card and its distance
  series.py register --name "Series Name" --aliases "a,b" --image card.png [--hold 2.0] [--skill-dir DIR]

Pass --skill-dir to read/write a writable copy of the skill (the installed skill folder may be read-only).
"""
import argparse, json, re, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image

DEFAULT_SKILL = Path(__file__).resolve().parent.parent


def series_dir(skill):
    return Path(skill) / 'assets' / 'series'


def load_all(skill):
    out = []
    d = series_dir(skill)
    if d.exists():
        for p in sorted(d.iterdir()):
            f = p / 'series.json'
            if f.exists():
                s = json.load(open(f))
                s['dir'] = str(p)
                s['endcard_path'] = str(p / s.get('endcard', 'endcard.png'))
                out.append(s)
    return out


def norm(t):
    t = t.lower().replace('-', ' ')
    t = re.sub(r'[^a-z0-9 ]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()


def match_text(skill, text):
    t = f' {norm(text)} '
    best = None
    for s in load_all(skill):
        for a in [s['name'], s['slug'].replace('-', ' ')] + s.get('aliases', []):
            a = norm(a)
            if a and f' {a} ' in t and (best is None or len(a) > best[0]):
                best = (len(a), s)
    return best[1] if best else None


def thumb(path):
    im = Image.open(path).convert('L').resize((72, 128), Image.BILINEAR)
    return np.asarray(im, dtype=np.float32)


def match_image(skill, img):
    a = thumb(img)
    res = sorted(((float(np.abs(a - thumb(s['endcard_path'])).mean()), s) for s in load_all(skill)),
                 key=lambda x: x[0])
    return res


def slugify(name):
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', name.lower())).strip('-')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'match', 'match-image', 'register'])
    ap.add_argument('arg', nargs='?')
    ap.add_argument('--skill-dir', default=str(DEFAULT_SKILL))
    ap.add_argument('--name'); ap.add_argument('--aliases', default='')
    ap.add_argument('--image'); ap.add_argument('--hold', type=float, default=2.03)
    a = ap.parse_args()

    if a.cmd == 'list':
        for s in load_all(a.skill_dir):
            print(f"{s['slug']}: {s['name']}  (aliases: {', '.join(s.get('aliases', []))})  card: {s['endcard_path']}")
    elif a.cmd == 'match':
        s = match_text(a.skill_dir, a.arg or '')
        print(s['slug'] if s else 'NONE')
    elif a.cmd == 'match-image':
        for dist, s in match_image(a.skill_dir, a.arg):
            print(f"{s['slug']}\t{dist:.1f}\t{'SAME CARD' if dist < 6 else 'different'}")
    elif a.cmd == 'register':
        if not (a.name and a.image):
            sys.exit('register needs --name and --image')
        slug = slugify(a.name)
        d = series_dir(a.skill_dir) / slug
        d.mkdir(parents=True, exist_ok=True)
        im = Image.open(a.image).convert('RGB')
        w, h = im.size
        if abs(w / h - 9 / 16) > 0.02:
            print(f'warning: end card is {w}x{h}, not 9:16; it will be stretched to fill the frame')
        im.save(d / 'endcard.png')
        aliases = [x.strip() for x in a.aliases.split(',') if x.strip()]
        json.dump(dict(slug=slug, name=a.name, aliases=aliases, endcard='endcard.png', hold_seconds=a.hold),
                  open(d / 'series.json', 'w'), indent=2)
        print(f'registered {slug} in {d}')


if __name__ == '__main__':
    main()
