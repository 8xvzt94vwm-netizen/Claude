# Meet's house style (measured from his own reels)

Every number here was measured frame by frame from his "Daily Habits" reel
(`Dr_Meet_Gut_Health_Daily_Habits_Baskerville_v6`). The goal is that a new episode is indistinguishable from
his own edits. Don't "improve" the look per episode. If he wants a change, it applies to every episode: edit
`scripts/gfx.py` and this file together.

## Picture

- **Natural footage.** Only a light clean-up (contrast and saturation +3%). No film grade, grain, vignette or
  colour cast.
- **Static frames and hard cuts.** Nothing moves inside a clip: no push-ins, drifts or whip pans.
- **Framing:** his face is centred, about 340 px wide, its centre a third of the way down (y ≈ 630). Footage where
  he sits smaller is reframed (`plan.py --zoom`). His face is lit to about luma 108. A shot that is darker or
  brighter is eased 80% of the way there with one exposure-style curve per shot. The curve moves at most about
  one stop up or a third of a stop down, keeps blacks black and rolls off highlights.
- **Jump cuts.** A shot opens as filmed (1.0x). The jump cuts inside it alternate a gentle 1.12x punch-in centred
  on his face and the 1.0x frame.
- **Rhythm.** Pauses are trimmed to 0.22 s after a sentence, 0.14 s after a comma, and 0.10 s elsewhere.

## Palette and type

| Token | Value | Use |
|---|---|---|
| cream | `#FCF3E0` (252,243,224) | first headline line, lead line, small captions, strike line |
| coral | `#F48A5E` (244,138,94) | second headline line (the payoff), side-layout follow-up lines |
| coral stroke | (242,152,114) | swash and arcs (thin strokes read a touch lighter) |
| slate | `#29363A` (41,54,58) | the bottom gradient |
| tag cream / dash | (246,234,219) / (214,136,96) | the name tag |

- **Font:** Libre Baskerville Bold for everything, tracked +5% (0.05 em). Hindi words (e.g. "रिपोर्टनामा") are set
  in Noto Serif Devanagari Bold on the same baseline, untracked so the headline bar stays joined.
- **Shadow:** every piece of type has a soft drop shadow (offset 2,4 px; blur 5; 62% of a near-black teal).
- **Case:** sentence case. A phrase ends with a full stop, a comma or "...". Never ALL CAPS, never italics.

## Layout (1080x1920)

- **Name tag (always on):** a coral dash at x 62–99, y 181, then "Dr Meet Desai" in 30 px tracked Baskerville at
  x 116 with its baseline at y 196.
- **Gradient (always on):** slate, fully clear above y 1030 and solid from y 1580 down (smoothstep between). The
  desk stays visible behind the captions; the bottom is solid for the Reels UI. It is not drawn again when the
  source is one of his edits, which already carries it.
- **Headline block** (the default, one idea per block):

  | Line | Size | Baseline | Colour |
  |---|---|---|---|
  | optional lead line | 44 px | 132 px above line 1 | cream |
  | line 1 (setup) | auto, ≤ 88 px | y 1312 | cream |
  | line 2 (payoff) | same as line 1 | y 1426 | coral |

  - Lines are centred. The size is the largest (≤ 88 px) at which the longest line fits 880 px, and both lines
    share it.
  - A one-line block sits on y 1369. A three-line block sits on 1255 / 1369 / 1483.
  - **swash:** a smile-shaped coral stroke (thin at the ends, 4 px in the middle, 31 px sag). Its lowest point is
    123 px under the last baseline (the ends about 92 px under) and it spans 84% of the widest line. Use it under the hook.
  - **arcs:** three concentric coral arcs (radii 73/103/133 px, 2.6 px stroke), centred at the end of the last line
    and 64 px below its baseline. Use it for "too", "also", ripple-effect lines.
  - **strike:** a 4 px cream line through the x-height of one line, from its first letter to its last letter
    (trailing punctuation not struck). Use it for "no X" or "not X".
- **Caption block** (illustration + small caption):
  - Small cream lines are centred, 54 px for two lines and 58 px for one. Baselines are 1532 / 1609 for two lines,
    1576 for one.
  - The 3D illustrations stand on the desk with their bottom at y 1480. They are 320 px tall alone, 280 px for two,
    and 230–240 px for three or four, in a row centred on the frame with slight overlaps.
- **Side block** (illustration left, text right):
  - The illustration sits at the left, 290 px tall, bottom-centre (235, 1450).
  - The lines (57 px) are centred on x 702, 93 px apart, around y 1359. The first line is cream and the rest are
    coral, like "Why it happens. / What you can / change.".
- **CTA (end of every episode):** the series call to action as a headline block (cream "Follow the", coral
  "<Series> series."), from the end of his last word to the end of the reel (about 1.2–1.4 s).

## Motion

Short and quiet. Nothing bounces except the illustrations' pop.

- **Block in:** each line fades in over 0.17 s while rising 24 px (ease-out), 0.07 s after the line above. The
  swash draws on left to right in 0.3 s. The arcs draw on in 0.4 s, 0.06 s apart. The strike draws on in 0.22 s,
  on its word.
- **Block out:** a 0.10 s fade with a 10 px drop, just before the next block comes in. There is always exactly one
  block on screen.
- **Illustrations:** each pops up from the desk on its word: from 62% size to 100% with a slight overshoot over
  0.45 s, fading in over 0.15 s, anchored at the bottom centre.
- **Glide:** the same illustration (the same `id`) in back-to-back blocks doesn't pop again. It glides to its new
  place and size over 0.4 s; for example, the stomach moves from the centre to the left for a side block.

## Illustrations

- His look is matte, clay-like 3D objects sitting on the desk.
- `assets/illus/stomach.png` is his own illustration, cut out of his reel; it is used as it is.
- The other ~90 bundled ones (and every emoji after `setup.sh`) are Microsoft Fluent 3D emoji (MIT). They are given
  his muted, chalky finish (68% saturation, a warm lift) and a soft contact shadow automatically.
- Use one object per idea. Pick the literal noun he says: moon for sleep, alarm clock for timing, salad for fibre,
  stomach for digestion.

## Sound

- His voice only, with no music and no sound effects (his reels have none).
- Loudness is normalised to -14 LUFS integrated, -1.5 dBTP.

## Face guard (never optional)

Meet's face is never covered, not even for one frame.

1. `faces.json` (Haar detections, about 10 per second) is mapped through `framing.json` to a face track for every
   output frame.
2. The keep-out box is the face box widened 0.8x its width to each side, 1.0x up and 0.8x down, and unioned over
   ±0.25 s.
3. A block whose top would reach the keep-out box is moved down, until its bottom reaches y 1760.
4. After drawing, the whole overlay (tag, gradient, blocks) has its alpha forced to 0 inside the keep-out box,
   feathered 28 px outward. The name tag fades out while the box reaches it.
5. The render reports `FACE GUARD PASSED/FAILED`. `facecheck.py` then re-detects his face independently and
   compares the final video with `base.mp4` inside the face box.
