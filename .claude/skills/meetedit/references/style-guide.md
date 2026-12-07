# Dr Meet Desai house style

The fonts and palette come from Meet's own edit ("Dr_Meet_Gut_Health_Daily_Habits_Baskerville_v6"). The motion language was
designed for this skill to be sharper and more editorial than /shreejaedit's soft, bubbly style. It's implemented in
`scripts/gfx.py`. Read this before designing a new element type, so it matches.

## Palette

| Name | RGB | Hex | Use |
|---|---|---|---|
| SLATE | 15, 28, 32 | #0F1C20 | gradient, card fill (alpha ~232), iris backdrop |
| SLATE2 | 28, 46, 52 | #1C2E34 | lighter slate, end-card top |
| CREAM | 250, 243, 232 | #FAF3E8 | main text |
| CORAL | 219, 142, 94 | #DB8E5E | accent: emphasis, underline, rules, numbers, iris |
| CORAL_L | 240, 182, 142 | #F0B68E | secondary accent: labels, subtitles |
| INK | 10, 18, 21 | | all shadows |
| divider | 70, 92, 98 | | list dividers, timeline track |

## Type (Libre Baskerville, OFL)

| Use | Face | Size |
|---|---|---|
| Hook | Bold, last words Bold Italic coral | 96 (auto-shrinks) |
| Captions | Bold, emphasis Bold Italic coral | 72 |
| Stat number | Bold 170 + Bold Italic suffix 84 | |
| List rows | Bold Italic coral numbers 44 + Bold 50 text | |
| Labels, quotes | Italic 40–50 | |
| Small caps titles | Regular 28, letter-spaced +4, CORAL_L | |
| Brand tag | Bold 30, cream, with a short cream dash | |

## Frame

- A slate gradient rises from y 820 (alpha 0), reaches about 0.84 by y 1440, and is a little stronger near the bottom. It's always on during the speaking part.
- **Lower stage:** graphics are centred around y 1110, and captions sit at baseline 1480. The face (y ≈ 300–760) stays clear.

## Motion vocabulary

- **Mask rise** (signature): the element slides up into view from behind an invisible line at its own bottom edge. It uses expo-out over 0.26–0.45 s, travels 55–70% of its height, and settles from 1.04 to 1.0 in scale.
- **Exit:** sinks 40 px with an ease-in fade (0.18–0.25 s). Hook words sink back behind their mask.
- **Captions:**
  - Words rise in individually 0.07 s before they're spoken.
  - A 5 px coral underline glides from the previous word to the active word (expo, 0.18 s).
  - Groups hard-cut. Before a pause of 0.6 s or more they lift 18 px and fade instead.
- **Slam:** scale 1.6 → 1 (expo, 0.28 s) with two ghost copies at 22% and 10% alpha. Used for keywords.
- **Swing:** scale 0.7 → 1 with back-ease and a −8° rotation settle. Used for chips and images.
- **Spin:** −40° and scale 0.3 → 1, then a ±6 px float. Used for emoji.
- **Draw-ons:**
  - Card top rules (coral, 4 px) and list dividers draw in left to right (ease-in-out).
  - Strike lines draw on their word.
  - Rings fill over 0.8 s, and stats count up over 0.7 s (ease-out cubic).
- **Iris to end card:** a coral disc grows from the centre over 0.30 s (ease-in), then a hole opens over 0.45 s (expo), revealing the series card. A riser plays before it and a thump at the reveal.

## Sound

- **thump:** 95 → 45 Hz body with a click, 0.22 s. Used on the hook start, stats, keywords and the iris.
- **click:** a 35 ms bright tick. Used on list rows and chips.
- **tick:** 1.8 kHz, 30 ms. Used on counters (8 ticks) and timeline nodes.
- **swipe:** a 0.22 s noise sweep. Used on the hook swash, rings, quotes and strikes.
- **riser:** a 0.45 s noise sweep into the iris.
- **Mix:** -14 LUFS integrated, -1.5 dBTP, linear two-pass loudnorm.

## Cutting and framing (shared engine)

This works exactly like /shreejaedit:
- pauses are trimmed (0.22 / 0.14 / 0.10 s by punctuation);
- 1.10× / 1.26× face-centred punch-ins alternate with a 3% push, and each new shot gets a 7% settle;
- the grade is contrast 1.04, saturation 1.10, light unsharp; output is 1080×1920, 30 fps.

The speech threshold adapts to the room: −40 dB, or 10 dB above the noise floor.

## Series end cards

`assets/series/<slug>/endcard.png` is fixed per series. `scripts/make_endcard.py` designs a new card in this style:
- a slate gradient with a warm glow and faint coral arcs;
- "DR MEET DESAI" in spaced caps;
- the series title in Bold, with the last word in coral italic;
- a coral rule, an italic kicker, and a coral-outlined call-to-action pill.
