#!/usr/bin/env python3
"""Rendered PNGs -> the WebP files the page loads.   python3 to_web.py RAW_FOLDER"""
import sys, os, glob
from PIL import Image
src = sys.argv[1]; out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'riya-udit', 'img'); os.makedirs(out + '/curtain', exist_ok=True); tot = 0
for f in sorted(glob.glob(src + '/*.png')):
    n = os.path.basename(f)[:-4]; im = Image.open(f)
    if n == 'doors': im = im.convert('RGB'); q = 84
    elif n.startswith('curtain_'): q = 74; n = 'curtain/' + n[8:]
    else:
        q = 86
        if n not in ('garden', 'garland', 'heart'): im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 10 else 0).getbbox())
    p = f'{out}/{n}.webp'; im.save(p, quality=q, method=5); tot += os.path.getsize(p); 'curtain/' in n or print(n, im.size, os.path.getsize(p) // 1024, 'KB')
print('total KB', tot // 1024)
