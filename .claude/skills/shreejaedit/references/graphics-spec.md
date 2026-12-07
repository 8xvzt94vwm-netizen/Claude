# spec.json reference

`gfx.py` reads one JSON file per episode. It controls only *what* appears and *when*. Every visual
property (colours, fonts, sizes, shadows, animation curves, sound effects) is fixed in the scripts.

Contents: [Top level](#top-level) · [Time references](#time-references) · [hook](#hook) ·
[captions](#captions) · [Element types](#element-types) · [Layout zones](#layout-zones) · [Checklist](#checklist)

## Top level

```json
{
  "title": "Before the Two Lines EP 4",          // free text, for your own reference
  "hook": { ... },                                 // optional big opening title
  "captions": { ... },                             // emphasis, fixes, optional manual grouping
  "elements": [ { "type": "...", ... }, ... ]      // graphics, any order
}
```

The series/end card is **not** in the spec. It comes from `plan.py --series`.

## Time references

Every `in`, `out` and `at` field takes a time reference. Times are on the **edited** timeline.

| Form | Meaning |
|---|---|
| `"doctor"` | the word "doctor" (first occurrence) |
| `{"word": "earlier", "occ": 1}` | the 2nd occurrence (occ counts from 0, across the whole transcript including the hook) |
| `{"word": "two lines"}` | a phrase: start = first word, end = last word |
| `{"word": "x", "edge": "start"\|"end", "offset": 0.1}` | choose the edge and shift in seconds |
| `{"shot": 2, "offset": 0.12}` | when source shot 2 (the `s2` in analyze's word list) first appears |
| `{"t": 12.5}` or `12.5` | an absolute time in seconds |
| `{"min": [ref, ref]}` / `{"max": [...]}` | earliest or latest of several refs (plus an optional offset) |
| `"end"` | stays until the wipe into the end card |

Word matching is case-insensitive and ignores punctuation: "Doctor," matches `"doctor"` and "well-being" matches `"well-being"`.

**Defaults when you give a word without `edge`/`offset`:**
- `in`: word start − 0.06 s (the graphic lands just before the word is heard)
- `out`: word end + 0.10 s
- `at` (timeline nodes, test-strip bars): word start exactly

If a word can't be found, `gfx.py` stops with `SPEC ERROR` and lists close matches.

## hook

Big two-line title at the top while the opening words are spoken. Each word pops in as it is said.

```json
"hook": {
  "words": 6,                                       // how many opening words form the hook (not captioned)
  "display": ["Planning","to","have","a","baby","someday?"],   // optional: fixed spelling/punctuation, 1 per word
  "lines": [[0,1,2],[3,4,5]],                       // optional: word indices per line (auto-balanced if omitted)
  "pink_from": 4,                                   // optional: words from this index are light pink (default: last 2)
  "emoji": "👶",                                    // optional: tilted emoji beside line 1
  "emoji_word": 4,                                  // optional: which word makes the emoji appear (default pink_from)
  "out": {"shot": 1, "offset": -0.16}               // optional: when it leaves (default: 0.16 s before the next word)
}
```
Font auto-shrinks if a line is wider than the frame. Keep it to 2 lines of about 3 words each. Omit `hook`
entirely to start captions from the first word.

## captions

```json
"captions": {
  "emphasis": ["gynecologist", "3 months", "two lines"],   // words or phrases shown light pink
  "fixes": {"gynaecologist": "gynecologist", "shreya": "Shreeja"},  // display spelling (key = word as transcribed)
  "groups": [2,3,4,1,2]                                   // optional manual group sizes (must sum to caption word count)
}
```
- The auto-chunker breaks at punctuation and pauses over 0.35 s. It keeps groups to 4 words or fewer, 19 characters or fewer and
  930 px or narrower, and avoids ending a group on a weak word ("the", "and", "to"...).
- `--dry` prints the groups and their sizes. Copy the sizes into `groups` and edit them to override.
- Captions sit at y ≈ 1325 (lower third), one line, max 930 px wide.

## Element types

Shared optional keys on every element: `x`, `y` (centre, px on the 1080×1920 frame) and
`sfx` (`"pop"` default, `"tick"`, `"swish"`, `"none"`). Every element needs `in` and `out`, except
items in lists, which have their own `in`, and the list shares one `out`.

### name_tag
Cream card, flower badge, slides in from the left with a swish. Use it once, when Dr. Shreeja introduces herself.
```json
{"type": "name_tag", "title": "Dr. Shreeja", "subtitle": "DOCTOR  &  MOTHER",
 "in": {"shot": 2, "offset": 0.12}, "out": {"word": "ideally", "edge": "start", "offset": -0.30}}
```
Defaults: title "Dr. Shreeja", subtitle "DOCTOR  &  MOTHER", y 300 (left-aligned at x 60).

### stat_card
A number or key fact. Calendar icon with the number, a big word and a small pink line.
```json
{"type": "stat_card", "number": "3", "big": "months", "small": "before conception",
 "in": {"word": "3", "offset": -0.12}, "out": {"shot": 3, "offset": 0.2}}
```
`"icon": "🩺"` uses an emoji in a pink circle instead of the calendar. Leave out `number` and `icon` for text only.
Default y 330. Width grows for long text (minimum 660).

### chips
1–3 rounded chips in a row. Each appears on its own word and they all leave together.
```json
{"type": "chips", "items": [{"label": "Doctor", "emoji": "🩺", "in": "doctor"},
                            {"label": "Mother", "emoji": "🤱", "in": "mother"}],
 "out": {"word": "thinking", "edge": "end", "offset": 0}}
```
Default y 330. Two chips sit at x 540 ± 190.

### chip_grid
2-column checklist of up to 8 chips (470 px wide). Use it for "health, lifestyle, finances..." lists.
```json
{"type": "chip_grid", "items": [{"label": "Health", "emoji": "💪", "in": "health"}, ...], "out": "..."}
```
Rows start at y 262 and are 116 px apart. Exits stagger by 0.03 s. An odd last item is centred.

### timeline
Card with a title, a grey track and 2–4 nodes. Each node pops with a tick and the pink progress line grows to it.
```json
{"type": "timeline", "title": "START THINKING EARLY",
 "nodes": [{"label": "6 months", "at": "6"}, {"label": "1 year", "at": "1"}, {"label": "2 years", "at": "2"}],
 "in": {"word": "maybe", "offset": -0.12}, "out": {"word": "better", "edge": "end", "offset": 0.12}}
```
Title in caps with letter spacing. Default y 330, size 940×300.

### sticker
Pink pill with white text, tilted −3.5°, for a punchy takeaway. Can share the screen with a card above it.
```json
{"type": "sticker", "text": "the earlier, the better", "emoji": "✨",
 "in": {"word": "earlier", "occ": 1, "offset": -0.04}, "out": {"word": "better", "edge": "end", "offset": 0.12}}
```
Default y 548 (just under a y-330 card), `rot` −3.5.

### pill
Big cream chip for a short instruction ("Give yourself time ⏳").
```json
{"type": "pill", "text": "Give yourself time", "emoji": "⏳", "in": {"word": "time", "offset": -0.08}, "out": "..."}
```
Default y 270. Pairs with `steps` at y 425 underneath.

### steps
Numbered tiles (1, 2, 3...) that rise in one by one.
```json
{"type": "steps", "items": [{"label": "Fix", "in": "fix"}, {"label": "Prepare", "in": "prepare"},
                            {"label": "Decide", "in": "informed"}], "out": "..."}
```
2–3 tiles fit, or 4 with short labels. Default y 425. Tiles are at least 300 px wide.

### test_strip
Pregnancy test. The two pink lines draw in on the given words. It's the signature graphic for "Before the Two Lines".
```json
{"type": "test_strip", "bars": ["two", "lines"], "in": {"word": "two", "offset": -0.16}, "out": "end"}
```
Default y 330. One bar is allowed (`"bars": ["one"]`).

### emoji
A single big emoji with a soft shadow, for a quick visual beat.
```json
{"type": "emoji", "char": "💗", "x": 820, "y": 520, "size": 140, "rot": 8, "in": "love", "out": {"word": "love", "offset": 0.8}}
```

## Layout zones

```
y    0 ┌──────────────────────┐
     │  (safe margin)       │
 250 │  TOP ZONE: hook,     │  one card at a time (stat_card / chips / timeline / pill / test_strip at ~270–330)
     │  cards, name tag     │  sticker or steps may sit under a card (y ~425–550)
 620 │                      │
     │  FACE                │  keep clear
1150 │                      │
1325 │  CAPTIONS            │  never put graphics here
1500 │  (Instagram UI)      │  bottom ~400 px is covered by the app's caption/buttons
1920 └──────────────────────┘
```

## Checklist
- Every word you reference exists (`--dry` passes with no SPEC ERROR).
- No `OVERLAP` warnings, except a sticker deliberately under a card.
- Nothing enters while the hook is still up, and nothing other than `"end"` elements is left on screen at the end.
- Aim for one element every 3–6 seconds. Not every sentence needs a graphic.
- Emoji are standard (Noto Color Emoji) and fit the topic. Avoid skin-tone and flag sequences.
