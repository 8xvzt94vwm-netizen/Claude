#!/usr/bin/env python3
"""English subtitles on the timing of the spoken-language SRT that gfx.py writes.

  srt_translate.py OUT-captions.srt english.txt OUT-captions-en.srt

english.txt holds one line per spoken sentence, in order (a sentence ends with . ? ! or ।, as gfx.py splits
them; blank lines and lines starting with # are ignored). Each translation is spread over the cues of its
sentence in proportion to their length, so it reads in step with him. Translate what he says, plainly; keep the
sentences he says in English as he said them.
"""
import sys


def cues(path):
    out = []
    for blk in open(path, encoding='utf-8').read().strip().split('\n\n'):
        l = blk.strip().split('\n')
        a, b = l[1].split(' --> ')
        out.append((a.strip(), b.strip(), ' '.join(l[2:])))
    return out


def main():
    src, en_path, dst = sys.argv[1:4]
    cs = cues(src)
    en = [l.strip() for l in open(en_path, encoding='utf-8') if l.strip() and not l.lstrip().startswith('#')]
    groups, g = [], []
    for c in cs:
        g.append(c)
        if c[2].rstrip()[-1:] in '.?!।': groups.append(g); g = []
    if g: groups.append(g)
    if len(groups) != len(en):
        for i, grp in enumerate(groups): print(f'{i + 1:3d}  ' + ' '.join(c[2] for c in grp), file=sys.stderr)
        sys.exit(f'{len(groups)} spoken sentences (listed above) but {len(en)} English lines in {en_path}')
    res = []
    for grp, line in zip(groups, en):
        words, n = line.split(), len(grp)
        weights = [max(1, len(c[2])) for c in grp]
        marks = [sum(weights[:k + 1]) / sum(weights) for k in range(n)]      # where each cue ends, 0..1
        total, parts, part, done, k = len(line), [], [], 0, 0
        for i, w in enumerate(words):
            part.append(w); done += len(w) + 1
            if k < n - 1 and done >= marks[k] * total and i < len(words) - 1:
                parts.append(part); part, k = [], k + 1
        parts.append(part)
        parts += [[]] * (n - len(parts))
        for (a, b, _), p in zip(grp, parts):
            if p: res.append([a, b, ' '.join(p)])
            elif res: res[-1][1] = b                  # nothing left for this cue: the previous one stays up
    open(dst, 'w', encoding='utf-8').write('\n'.join(f'{i + 1}\n{a} --> {b}\n{t}\n' for i, (a, b, t) in enumerate(res)))
    print(f'{len(res)} cues -> {dst}')


if __name__ == '__main__':
    main()
