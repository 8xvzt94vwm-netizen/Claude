# spec.json reference (Editorial Depth)

`spec.json` only says **what** appears and **when**. How it looks and moves is fixed in `scripts/gfx.py`.
Copy the shape of `examples/daily-habits-ep1-spec.json`.

```json
{
  "title": "free text, for you",
  "page": "auto",
  "brand": {"text": "Dr Meet Desai"},
  "captions": {"skip": 1, "emphasis": ["sleep", "gut health"], "fixes": {"fibre": "fiber"}, "groups": [5, 4]},
  "elements": [ ... ]
}
```

## Time references

Every `in`, `out` and `at` uses one of these forms:

| Form | Meaning |
|---|---|
| `"sleep"` | the word *sleep* (first occurrence). `in` → 0.06 s before it starts; `out` → 0.10 s after it ends |
| `{"word": "what’s", "occ": 1}` | the 2nd occurrence (`occ` counts from 0) |
| `{"word": "meal", "edge": "start", "offset": -0.15}` | explicit edge and offset in seconds |
| `{"word": "gut health"}` | a phrase: the first word's start / last word's end |
| `{"t": 4.2}` or `4.2` | output seconds (only when no word fits) |
| `{"shot": 2, "offset": 0.3}` | 0.3 s after shot 2 starts |
| `{"min": [ref, ref]}` / `{"max": [...]}` | earliest / latest of several |
| `"end"` | when speech ends (the snapshot ending starts here) |

Words are matched without regard to case or punctuation ("What’s," = "whats"). Run `gfx.py --dry`: a bad reference stops with `spec error:` and suggests close matches.

## Top-level keys

- **`page`**:
  - `"auto"` (default) becomes `"solid"` when `plan.py` was run with `--burned-in`. That means the source already has captions or graphics burned into its lower part, and an opaque page hides them.
  - Otherwise `"auto"` becomes `"soft"`: a dark gradient for legibility over raw footage.
  - `"none"` means no page.
- **`brand`**: the small spaced-caps name at the top left. It hides itself while a masthead is up.
- **`captions`**:
  - `skip`: leave the first N words out of the captions because a masthead says them (e.g. "What?"). They still go into the SRT.
  - `emphasis`: words or phrases shown in **coral bold italic** (10–20 key terms). A multi-word phrase is never split across caption groups.
  - `fixes`: display corrections for mis-heard words (`{"heard": "meant"}`). Never change what was said.
  - `groups`: manual group sizes (word counts) if `--dry` shows an awkward split. Usually leave it out.

## Elements

There are two families of elements:

- **Depth** elements stand *behind* Meet. His head and body pass in front of them.
- **Front** elements live on the page, in the band between his face and the captions (y ≈ 1125–1368).

The layout engine places front elements below the face keep-out zone automatically. The face guard then erases anything that would still reach his face.

Only **one front element at a time**, because they share the band. End one before the next starts; `--dry` warns if they overlap. A depth element and a front element can overlap in time.

### masthead (depth): the signature

```json
{"type": "masthead", "text": "Habits", "in": {"word": "break", "offset": -0.1}, "out": {"t": 19.85}}
{"type": "masthead", "text": "lifestyle.", "style": "italic", "color": "coral", "in": "improving", "out": "end"}
```

A giant serif word above and behind Meet's head, like a magazine masthead. The letters rise in one by one with a low boom. It's sized automatically so his head overlaps only its bottom ~30%.

- Use one word, or two short ones at most. 4–7 letters reads best; long words come out small.
- `style`: `"caps"` (the default: cream bold capitals) or `"italic"` (as typed, bold italic, usually with `"color": "coral"`).
- `base.py --spec` reframes clips under a masthead to 1.0x for headroom. So **run base.py after writing the spec**, and re-run it if mastheads move.
- A masthead must end before a shot change (a whip). Otherwise `--dry` warns: `overlaps a whip transition`.
- `--dry` reports `head overlaps N%`. Above ~55% a WARNING says the shot is too tight. Use a shorter word, or move it to a shot with more headroom.
- Use 3–5 per reel: the hook word, the series idea, one or two key nouns, and the final word.

### depth_image (depth)

```json
{"type": "depth_image", "path": "/abs/stomach.png", "side": "right", "width": 330, "in": "digestive", "out": "system"}
```

A transparent PNG standing on the wall beside his head, behind him. `side` is `left` or `right`.

### index (front)

```json
{"type": "index", "title": "How you live", "items": [
   {"text": "Sleep", "in": "sleep"}, {"text": "Stress", "in": "stress"},
   {"text": "Movement", "in": "movement"}, {"text": "Hydration", "in": "hydration"}],
 "out": {"word": "meal", "edge": "start", "offset": -0.15}}
```

A numbered index (i. ii. iii. in coral italic). Each item types itself out behind a coral caret, with typewriter keys, as he says it.

- `title` (optional): spaced caps with a hairline.
- `cols`: 1 or 2. The default is 2 when there are 4 or more items.
- Up to 3 rows fit. In 2 columns, keep items under ~16 characters.

### ticker (front)

```json
{"type": "ticker", "items": [{"text": "Meal timings", "in": "meal"}, {"text": "Fiber", "in": "fiber"}],
 "out": {"word": "system", "edge": "start"}}
```

Big serif words on a conveyor. Each new item slides in at the right, filled coral. Earlier items turn into outlines and drift off to the left. Use it for fast lists (3–6 items said quickly).

### strike (front)

```json
{"type": "strike", "text": "Complicated medical jargon", "in": "complicated", "at": "jargon", "out": "just"}
```

An italic phrase that gets scribbled out with a coral pen stroke at `at` (with a pen-scratch sound), then dims.

### quote (front)

```json
{"type": "quote", "text": "Improve your lifestyle, improve your gut.", "in": "sometimes", "out": "end"}
```

A pull quote: a hanging coral “ and italic lines that wipe on. Use it for the takeaway near the end, in 3 lines or fewer.

### stat (front)

```json
{"type": "stat", "value": 70, "suffix": "%", "label": "of your immune cells live in the gut", "in": "seventy", "out": "gut"}
```

A big coral number that counts up, with an italic label beside it (3 short lines at most). `prefix`, `suffix` and `decimals` are optional.

### label (front)

```json
{"type": "label", "text": "Daily Habits — the series", "in": {"t": 0.15}, "out": {"word": "eat", "edge": "end"}}
```

Small coral spaced caps that type on, with a hairline. Good during the opening masthead.

### image (front)

```json
{"type": "image", "path": "/abs/apple.png", "align": "right", "rotate": -3, "in": "fiber", "out": "sugar"}
```

The user's picture as a small tilted print with a cream border. Use `border: false` for a cut-out PNG.

## What is automatic (not in the spec)

- **Captions:** every spoken word after `skip`, grouped into 1–2 line editorial blocks in the left column with a coral rule. Upcoming words wait as 30% ghosts and light up as he says them.
- **Transitions and ending:** whip transitions (with a whoosh) at shot changes, and the snapshot ending (shutter, photo print, end card).
- **Face guard:** face tracking, the keep-out layout, the hard erase and the per-frame check.

## Checklist before rendering

1. Run `gfx.py --dry`. There must be no `spec error`, and every `WARNING` must be fixed or knowingly accepted.
2. Re-run `base.py --spec` whenever mastheads were added or moved.
3. Run `--preview` at one moment inside every element and at 2–3 points in the ending. *Look* at `previews.jpg`.
4. Do the full render. The log must end with `FACE GUARD PASSED`, and then `facecheck.py` must say `FACE CHECK PASSED`.
