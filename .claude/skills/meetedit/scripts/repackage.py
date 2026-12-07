#!/usr/bin/env python3
"""Zip a (modified) copy of the skill into a .skill file the user can save again.

  repackage.py SKILL_DIR OUT_DIR      -> OUT_DIR/shreejaedit.skill

Used after registering a new series, so the new end card becomes part of the saved skill.
"""
import re, sys, zipfile
from pathlib import Path

src = Path(sys.argv[1]).resolve()
m = re.search(r'^name:\s*(\S+)', (src / 'SKILL.md').read_text(), re.M)
name = m.group(1) if m else src.name
out = Path(sys.argv[2]).resolve() / f'{name}.skill'
skip_dirs = {'__pycache__', 'node_modules', '.git'}
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for p in sorted(src.rglob('*')):
        rel = p.relative_to(src)
        if p.is_dir() or skip_dirs & set(rel.parts) or p.suffix == '.pyc' or p.name == '.DS_Store':
            continue
        if rel.parts[0] == 'evals':
            continue
        z.write(p, Path(name) / rel)
print(out)
