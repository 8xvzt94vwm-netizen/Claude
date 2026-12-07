"""Small helpers shared by the pipeline scripts."""
import re


def norm_word(s):
    """How words are matched in spec.json: lowercase, letters/digits/hyphens only ("Doctor," -> "doctor")."""
    return re.sub(r'[^a-z0-9\-]', '', s.lower())


def merge_words(ws, t0='t0', t1='t1'):
    """Whisper sometimes splits hyphenated words ("well", "-being"); glue them back together."""
    out = []
    for w in ws:
        if w['text'].startswith('-') and out:
            out[-1]['text'] += w['text']; out[-1][t1] = w[t1]
        else:
            out.append(dict(w))
    return out
