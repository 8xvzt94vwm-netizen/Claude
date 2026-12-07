# spec.json reference (meetedit)

`gfx.py` reads one JSON file per episode. It controls only *what* appears and *when*. The look is fixed in the scripts.

Contents: [Top level](#top-level) · [Time references](#time-references) · [hook](#hook) · [captions](#captions) ·
[Elements](#element-types) · [Layout](#layout) · [Checklist](#checklist)

## Top level

```json
{
  "title": "Daily Habits EP 2 - sleep",              // your own reference
  "brand": {"text": "Dr Meet Desai"},                 // top-left tag; null hides it
  "hook": { ... },
  "captions": { ... },
  "elements": [ ... ]
}
```
The series/end card comes from `plan.py --series`, not from the spec.

## Time references

Times are on the **edited** timeline.

| Form | Meaning |
|---|---|
| `"sleep"` | the word "sleep" (first occurrence) |
| `{"word": "why", "occ": 1}` | the 2nd occurrence, counted from 0 across the whole transcript |
| `{"word": "daily habits"}` | a phrase (start = first word, end = last word) |
| `{"word": "x", "edge": "start"\|"end", "offset": -0.1}` | choose the edge and shift in seconds |
| `{"shot": 2, "offset": 0.1}` | when source shot 2 (`s2` in analyze's list) first appears |
| `{"t": 12.5}` / `12.5` | absolute seconds |
| `{"min": [..]}` / `{"max": [..]}` | earliest or latest of several refs |
| `"end"` | until the iris into the end card |

Defaults when a word is given without edge or offset:
- `in`: word start − 0.06
- `out`: **word end** + 0.10. Write `"edge": "start"` to leave before a word is said.
- `at`: word start

Curly and straight apostrophes are different characters, so match what analyze printed. Punctuation is ignored.

## hook

```json
"hook": {
  "words": 10,                                  // opening words used as the hook (not captioned)
  "display": ["What?", "Your", "gut", ...],     // optional fixed spelling, one per word
  "lines": [[0,1,2],[3,4,5,6],[7,8,9]],         // optional, auto-balanced into 2 lines if omitted
  "accent_from": 7,                             // words from here are coral italic (default: last 2)
  "kicker": "Daily Habits",                     // small coral caps line above the hook, between dashes
  "out": {"word": "it", "edge": "start", "offset": -0.12}   // optional, default: 0.12 s before the next word
}
```
The hook sits on the lower stage (around y 1330). Each word rises in as it's said, a coral swash draws under
the last line, then all words sink away.

## captions

```json
"captions": {
  "emphasis": ["sleep", "gut health", "lifestyle"],   // coral italic
  "fixes": {"fibre": "fiber"},                          // display spelling
  "groups": [2,4,3]                                     // optional manual group sizes
}
```
- One line, baseline y 1480, Libre Baskerville Bold 72.
- Groups are 5 words or fewer, 24 letters or fewer, and 940 px or narrower. They split at punctuation and pauses and avoid ending on weak words.
- `--dry` prints the groups.

## Element types

Shared optional keys: `x`, `y` (centre px on 1080×1920) and `sfx` (`thump`, `click`, `tick`, `pop`, `swipe`, `riser`, `none`).
The default `y` is the stage centre, **1110**.

### stat
A number that counts up on a slate card, with an italic label underneath.
```json
{"type": "stat", "value": "70", "suffix": "%", "label": "of your immune system lives in the gut",
 "in": "seventy", "out": {"word": "gut", "occ": 2}}
```
Non-numeric `value`s ("8h", "2-3") are shown without counting. Use `prefix` for "₹" or "~".

### list
Numbered rows ("01 Sleep"). The card grows one row at a time as each item is said, with a click per row.
```json
{"type": "list", "title": "How you live", "items": [{"text": "Sleep", "in": "sleep"}, ...],
 "out": {"word": "meal", "edge": "start", "offset": -0.15}}
```
Use 2–5 items. Keep the text short (about 20 characters). The title is optional, shown in small coral caps.

### chips
Outlined capsules with emoji that swing in one by one and wrap onto rows.
```json
{"type": "chips", "items": [{"text": "Fiber", "emoji": "🥦", "in": "fiber"}, ...], "out": "..."}
```

### keyword
One phrase slams in (scale 1.6 → 1 with ghost trails and a thump). Coral italic by default.
```json
{"type": "keyword", "text": "Daily Habits", "size": 130, "in": "daily", "out": {"word": "no", "edge": "start"}}
```
Options: `"italic": false`, `"color": "cream"`. It warns if wider than 1000 px.

### strike
Text that gets a coral line drawn through it on a chosen word, then dims. Use it for myths and "not this".
```json
{"type": "strike", "text": "Complicated medical jargon", "in": "no", "at": "jargon", "out": {"word": "jargon", "offset": 0.5}}
```

### ring
A circular progress ring that fills to `value`%, with centre text and a label.
```json
{"type": "ring", "value": 80, "center": "80%", "label": "of serotonin is made in the gut", "in": "...", "out": "..."}
```

### quote
A big coral quotation mark, then the lines unfold. Best for the closing takeaway. `by` is optional.
```json
{"type": "quote", "text": "Better gut health begins with a better lifestyle.", "in": "sometimes", "out": "end"}
```

### timeline
Use 2–5 nodes. A line draws across, and each node pops with a pulse ring on its word.
```json
{"type": "timeline", "title": "After a meal", "nodes": [{"label": "0 min", "at": "eat"}, {"label": "2 hrs", "at": "two"}],
 "in": "...", "out": "..."}
```

### name_tag
Top-left lower third. A coral bar grows, then the name and an italic subtitle slide out from behind it. Use it once.
```json
{"type": "name_tag", "title": "Dr Meet Desai", "subtitle": "Gut health, made simple", "in": {"shot": 1}, "out": "..."}
```
Use subtitle text the user has confirmed. Don't invent credentials.

### emoji
A single emoji spins in and floats gently.
```json
{"type": "emoji", "char": "🦠", "x": 820, "y": 1050, "size": 150, "in": "bacteria", "out": "..."}
```

### image
A transparent PNG supplied by the user, such as a 3D apple or stomach like in his own edits. It swings in with a soft shadow.
```json
{"type": "image", "path": "stomach.png", "width": 420, "x": 540, "y": 1100, "in": "digestive", "out": "..."}
```
`path` is relative to the spec file. `anim` can be `swing` (default), `rise`, `slam` or `spin`.

## Layout

```
y    0 ┌──────────────────────┐
  110  │ — Dr Meet Desai      │  brand tag (fixed); name_tag around y 250
       │                      │
  300  │   FACE (keep clear)  │  Meet sits high in frame; --dry warns if a card's top is in 300–760
  760  │                      │
  900  │  STAGE: graphics     │  default centre y 1110; hook lines ~1150–1400
 1380  │                      │
 1480  │  CAPTIONS            │  baseline 1480
 1600  │  (Instagram UI)      │
 1920  └──────────────────────┘
```

## Checklist
- `--dry`: no SPEC ERROR, no OVERLAP, and no "may cover the face" warning unless you checked that preview.
- Only one stage graphic at a time, and nothing during the hook.
- One graphic every 3–6 s. The final takeaway works well as a `quote` that stays until `"end"`.
