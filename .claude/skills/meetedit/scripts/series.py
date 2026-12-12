#!/usr/bin/env python3
"""Series registry: every series has one fixed ending, the same in every episode.

The ending is his call to action, set in the house headline style over the end of his last shot, e.g.
  Follow the                (cream)
  Daily Habits series.      (coral)

  series.py list
  series.py match "<what the user typed>"          -> prints the slug, or NONE
  series.py register --name "Series Name" [--slug series-name] [--aliases "a,b"]
                     [--cta "Follow the|Series Name series."] [--cta-seconds 1.6] [--skill-dir DIR]

--cta: the lines separated by "|"; the first line is cream, the rest coral (his pattern). Default:
"Follow the|<Name> series.". Pass --skill-dir to write to a writable copy of the skill (the installed skill
folder may be read-only).
"""
import argparse, json, re
from pathlib import Path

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
                s = json.load(open(f, encoding='utf-8'))
                s['dir'] = str(p)
                s.setdefault('cta', [['Follow the', 'cream'], [f"{s['name']} series.", 'coral']])
                s.setdefault('cta_seconds', 1.6)
                out.append(s)
    return out


def norm(t):
    t = t.lower().replace('-', ' ')
    t = re.sub(r'[^a-z0-9\u0900-\u097f ]', ' ', t)          # keeps Devanagari series names matchable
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


def slugify(name):
    return re.sub(r'-+', '-', re.sub(r'[^a-z0-9]+', '-', name.lower())).strip('-')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['list', 'match', 'register'])
    ap.add_argument('arg', nargs='?')
    ap.add_argument('--skill-dir', default=str(DEFAULT_SKILL))
    ap.add_argument('--name'); ap.add_argument('--aliases', default='')
    ap.add_argument('--slug', default=None, help='folder name; needed when the name is not in Latin letters')
    ap.add_argument('--cta', default=None); ap.add_argument('--cta-seconds', type=float, default=1.6)
    a = ap.parse_args()

    if a.cmd == 'list':
        for s in load_all(a.skill_dir):
            lines = ' / '.join(t for t, _ in s['cta'])
            print(f"{s['slug']}: {s['name']}  (aliases: {', '.join(s.get('aliases', []))})  ending: \"{lines}\" "
                  f"{s['cta_seconds']}s")
    elif a.cmd == 'match':
        s = match_text(a.skill_dir, a.arg or '')
        print(s['slug'] if s else 'NONE')
    elif a.cmd == 'register':
        if not a.name:
            raise SystemExit('register needs --name')
        slug = slugify(a.slug or a.name)
        d = series_dir(a.skill_dir) / slug
        d.mkdir(parents=True, exist_ok=True)
        texts = [x.strip() for x in (a.cta or f'Follow the|{a.name} series.').split('|') if x.strip()]
        cta = [[t, 'cream' if i == 0 else 'coral'] for i, t in enumerate(texts)]
        aliases = [x.strip() for x in a.aliases.split(',') if x.strip()]
        json.dump(dict(slug=slug, name=a.name, aliases=aliases, cta=cta, cta_seconds=a.cta_seconds),
                  open(d / 'series.json', 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
        print(f'registered {slug} in {d}')


if __name__ == '__main__':
    main()
