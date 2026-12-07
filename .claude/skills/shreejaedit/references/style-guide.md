# House style (approved: Before the Two Lines, EP 3)

This is the look the creator approved. It is implemented in `scripts/plan.py`, `base.py` and `gfx.py`.
Read this when designing a *new* element type, so it matches, or when the user asks how something is styled.

## Palette (RGB)

| Name | RGB | Hex | Used for |
|---|---|---|---|
| CREAM | 251, 247, 242 | #FBF7F2 | card and chip backgrounds (alpha 250) |
| PLUM | 59, 36, 66 | #3B2442 | main text on cards, caption outline, calendar rings |
| PINK_D | 224, 98, 126 | #E0627E | accent: caption pill, sticker, numbers, progress line, test lines, wipe 1 |
| PINK | 239, 139, 156 | #EF8B9C | wipe 2 |
| PINK_L | 255, 199, 212 | #FFC7D4 | emphasised caption words, pink hook words |
| LAV | 182, 162, 219 | #B6A2DB | flower petals on the name tag |
| WHITE | 255, 255, 255 | | caption text, sticker text |
| SHADOW | 38, 16, 42 | #26102A | all drop shadows (never pure black) |
| track grey | 236, 222, 228 | | timeline track |

## Type

| Use | Font | Size (px on a 1080×1920 frame) |
|---|---|---|
| Hook title | Fredoka 700 | 104, white with a 10 px plum stroke, last words PINK_L |
| Captions | Nunito 900 | 70, white with an 8 px plum stroke |
| Card headings, chip labels | Fredoka 600 | 46–58 (chips 46, grid 42, pill 50, name 58) |
| Big stat word | Fredoka 700 | 86 |
| Small card lines | Nunito 800 | 31–36, PINK_D, caps lines letter-spaced +2/+3 |
| Sticker | Fredoka 700 | 50, white on PINK_D |
| Emoji | Noto Color Emoji | rendered at 109 and scaled (56 in chips, 120 in the hook) |

## Shapes

- Rounded corners everywhere: cards have a 40–46 radius, chips are full pills, step tiles have 34.
- Soft shadow: SHADOW colour at 28–32% alpha, 14–16 px blur, offset 8–10 px down.
- Hook words use a heavier shadow (55%, 12 px blur).
- Shapes are 4× supersampled for clean edges.

## Captions

- One line at y = 1325, 930 px max, 4 words max, 19 characters max, broken at natural phrases.
- **Active-word pill:** a PINK_D rounded pill sits behind the word being spoken. It slides from the previous word in 0.12 s (ease-out cubic) with a 7% size bump that settles over 0.2 s. The active word is redrawn white on top.
- Emphasised words are PINK_L when not active.
- Groups pop in over 0.16 s: scale 0.84 → 1 with back-ease (2.2) overshoot. Alpha reaches full in 0.064 s.
- Back-to-back groups hard-cut, so they never overlap. A group fades out over 0.12 s only before a pause of 0.6 s or more.
- Shadow: the same text in SHADOW at alpha 150, 7 px down, 9 px blur.

## Motion vocabulary

- **pop** (default entrance): scale 0.45 → 1 with back-ease overshoot (1.9), alpha full in a third of the duration. Duration 0.24–0.34 s.
- **slide** (name tag only): from 110 px left, ease-out cubic, 0.42 s. Exit 70 px left with a linear fade, 0.26 s.
- **rise** (step tiles): from 46 px below with scale 0.94 → 1, ease-out cubic.
- **exit:** alpha and scale (−18%) ease-in cubic, 0.14–0.26 s. List items stagger by 0.03 s.
- Graphics land about 0.06 s *before* their word. Cards leave about 0.1 s after the idea ends.
- **Timeline nodes:** pop at 0.3 → 1 with back-ease 2.4 and their label rises 30 px. The progress line eases in-out over 0.22 s, arriving with the word.
- **End wipe:** PINK_D, then PINK, half-width panels drop in over 0.19 s, the second 0.05 s later. They exit downward over 0.26 s, staggered, revealing the end card. A whoosh starts 0.26 s before.

## Sound effects (synthesised, mixed under the voice)

- pop: 1250 → 560 Hz chirp, 75 ms, on most entrances.
- tick: 2200 → 1400 Hz, 45 ms, on timeline nodes and test-strip lines.
- swish: soft filtered noise, 0.30 s, on the name tag.
- whoosh: 0.42 s, into the end card.
- The final mix is two-pass loudnorm to **−14 LUFS integrated, −1.5 dBTP** with linear gain, AAC 192k.

## Cutting and framing

- **Speech detection:** 10 ms RMS envelope. On at −40 dB, or 10 dB above the noise floor if the room is louder. Soft onsets and tails extend down to 10 dB lower.
- **Pause targets:** 0.22 s after `. ? !`, 0.14 s after `,`, 0.10 s otherwise. 60% of the pause is kept before the cut and 40% after.
- Cuts snap to frames (30 fps) and split at the original shot changes. Slivers under 8 frames without speech are dropped. A new shot is entered at most 0.10 s before its first word.
- **Framing:**
  - The face is placed at x 50%, y 45% of the crop.
  - Within a shot, jump cuts alternate **1.10×** and **1.26×** with a 3% ease-in-out push over each clip.
  - Every new shot starts with a 7% zoom settle (ease-out, 0.28 s).
  - A short opening title shot stays 1.0× with a 3.5% push.
- **Grade:** contrast 1.04, saturation 1.10, gamma 1.01, light unsharp (0.45). Output is 1080×1920, 30 fps, bt709, x264 CRF 17.
- **End card:** the series PNG, graded the same way, 1.0× with a 3.5% push, held for the series' `hold_seconds` (2.03 s for Before the Two Lines).

## Series end cards

`assets/series/<slug>/endcard.png` is the one image that closes every episode of that series. It is never edited per episode.
- **Before the Two Lines:** cream background, "Dr. Shreeja", "Before the Two Lines" with two pink lines, floral arch, and the tagline "Pregnancy preparation starts before pregnancy."
