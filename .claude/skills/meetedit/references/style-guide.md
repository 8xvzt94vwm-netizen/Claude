# Dr Meet Desai house style: "Editorial Depth"

The fonts and palette come from Meet's own edit ("Dr_Meet_Gut_Health_Daily_Habits_Baskerville_v6"). The
look is a printed magazine laid over cinema footage. It is deliberately the opposite of /shreejaedit's soft,
bubbly card style:

- no cards, pills, chips, bubbles, emoji or pop-ins
- type sits straight on the picture or on the page
- titles stand *behind* the subject

Everything is implemented in `scripts/base.py` (picture) and `scripts/gfx.py` (graphics). Read this before designing a new element type.

## The one rule: Meet's face is never covered

The rule is enforced by the code, not left to taste:

1. **Track.** `common.face_track` maps the face detections through each frame's crop (`framing.json`), giving his face position on every output frame.
2. **Keep out.** The keep-out zone is `cx ± 0.8w`, from `cy − 1.0w` (above the hair) to `cy + 0.8w` (chin and neck). It is the union over ±0.25 s, and full width during whips.
3. **Lay out.** `band()` places every front element below the keep-out zone. If an element doesn't fit, the render stops with a spec error rather than overlapping.
4. **Erase.**
   - **Front layer:** after drawing, its alpha is multiplied by zero inside the keep-out rectangle, feathered 28 px outward.
   - **Depth layer:** it is cut by the person matte and by a face ellipse (0.68w × 0.80w) that contains the whole face box. That ellipse protects the face even if segmentation fails.
5. **Prove.** gfx.py counts frames with any graphic pixel in the face box (`FACE GUARD`). `facecheck.py` re-detects the face in the clean footage and compares the final video pixel by pixel (`FACE CHECK`).

Never weaken any of these. A new element type must draw only into the front or depth canvas, so it is erased like everything else.

## Palette

| Name | RGB | Hex | Use |
|---|---|---|---|
| CREAM | 250, 243, 232 | #FAF3E8 | text, masthead letters, photo-print border, hairlines (alpha 60–90) |
| CORAL | 219, 142, 94 | #DB8E5E | accent: emphasis words, numerals, caret, rules, strike pen, the newest ticker item, italic mastheads |
| INK | 17, 15, 14 | #110F0E | the page (warm near-black, with fine grain) |
| shadow | 0, 0, 0 | | soft text shadows at alpha 0.38–0.5 |

The series end cards keep the slate (#0F1C20) of Meet's original design. Only the cards use it.

## Type (Libre Baskerville, OFL)

| Use | Face | Size |
|---|---|---|
| Masthead | Bold caps, tracking +3.5%, or Bold Italic | auto, up to ~430 px |
| Captions | Bold 70; emphasis Bold Italic 76 coral | 1–2 lines, left column, line height 90 |
| Index | Italic 44 coral numerals (i. ii.) + Bold 52 | spaced-caps title Bold 26 coral |
| Ticker | Bold 104: coral fill for the newest item, cream 2 px outline for older ones | |
| Strike | Italic 66 | coral pen line 7 px |
| Quote | Bold Italic 56 + Bold 190 coral “ | |
| Stat | Bold 150 coral + Italic 40 label | |
| Label, brand | Bold 26–28 / 23, spaced caps | |

## Layout (1080 × 1920)

- **Column:**
  - Captions and front graphics share the left edge `COL_X = 112`; the coral column rule sits at x = 82.
  - The right edge is `RIGHT_X = 935`, clear of the Reels buttons.
  - Nothing goes above y = 96 (`TOP_SAFE`).
- **Captions:** the last baseline is at y = 1548.
- **Front band:** y = 1125–1368, starting at least 34 px below the face keep-out zone.
- **Depth zone:** above and around his head. A masthead's baseline sits so that his hair overlaps about 30% of the letter height (20% for italics).
- **Page:**
  - **solid** (burned-in source): fades in over 170 px and is opaque from `lower × 1920 − 16`.
  - **soft** (raw footage): a gradient from y = 1080 to 1440, reaching 84% at most.

## Picture (base.py)

- **Grade:** warm mid-tones, slightly cool shadows, contrast 1.06. A light sharpen, then grain (σ ≈ 3.4, 2 px), then a soft vignette (corners −24%).
- **Framing:** jump cuts alternate 1.06x and 1.18x, each with a 2.5% push and a sideways drift whose direction alternates. Clips under a masthead are framed at 1.0x for headroom.
- **Shot changes:** a horizontal whip, 4 frames out and 5 frames in, with a 0.55-width slide, motion blur and a whoosh.
- **Static overlays:** when the source has burned-in overlays, static name tags and watermarks are inpainted away.
- **End card:** shown exactly as designed (no grade or grain), with a slow 3.5% push.

## Motion

| Thing | Motion |
|---|---|
| Masthead in | Letters rise 50% of their height and tighten from 107% tracking, staggered 45 ms, expo-out 0.6 s, with a low boom |
| Masthead out | Letters lift 22% and fade, right to left, over 0.3 s |
| Caption group | Lines slide up 24 px and fade in (60 ms stagger). Each word goes from 30% ghost to full (coral if emphasised) 50 ms before it is spoken. Exit: up 14 px and fade |
| Column rule | Grows down while captions run; shrinks up in pauses over 0.6 s |
| Index | The numeral appears first, then the text types at 30 characters a second behind a coral caret (keys sound), then a hairline draws |
| Ticker | The strip eases left (expo 0.55 s) so the newest item lands right-aligned, filled coral; older items cross-fade to outlines; a slow 16 px/s drift |
| Strike | Lines rise in; at `at` a wavy coral pen stroke draws across (0.32 s) with a scratch sound, then the text dims to 55% |
| Quote | The “ drops in 30 px; lines wipe on left to right, staggered 0.16 s |
| Ending | Shutter sound. The last frame freezes and shrinks to 63% inside a cream print border (expo 0.42 s), tilts −3.5°, holds, then falls off down-left (−14°) with a whoosh, revealing the end card |

## Sound

Every effect is synthesised in gfx.py (no files):

- `boom`: masthead
- `keys`: typewriter, for index, label and strike text
- `scratch`: strike
- `whoosh`: whips and the ending
- `slide`: ticker items and photos
- `swell`: quote and depth image
- `shutter`: ending
- `tick`: stat

The voice is untouched. The mix is normalised to -14 LUFS / -1.5 dBTP.

## Designing a new element

Subclass `El` in gfx.py:

- Set `depth = True` only if it belongs behind Meet.
- Get the vertical position from `band()` for front elements.
- Draw with `put_text` / `paste`.
- Register it in `BUILDERS`.
- Document it in `graphics-spec.md`.

Keep to the palette and typefaces, and use no boxes behind text. It should enter with a rise, type-on or wipe; never a pop or bounce.
