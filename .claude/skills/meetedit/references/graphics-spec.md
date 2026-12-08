# spec.json reference

`spec.json` says **what** appears on screen and **when**. The look (fonts, sizes, colours, positions, motion) is
fixed in `gfx.py`, because it is his look, measured from his own reels (`style-guide.md`). Don't try to restyle
through the spec.

```json
{
  "series": "daily-habits",
  "fixes": {"fibre": "fiber"},
  "blocks": [
    {"in": {"t": 0.05}, "lead": "Your gut reacts to", "lines": ["more than", "what you eat."], "swash": true},
    {"in": "how you live", "lines": ["How you live", "matters too."], "arcs": true},
    {"in": "your sleep", "caption": ["Sleep. Stress.", "Movement. Hydration."],
     "illus": [{"name": "moon", "at": "sleep"}, {"name": "spiral", "at": "stress"}]},
    {"in": "why is it", "side": ["Why it happens.", "What you can", "change."],
     "illus": [{"name": "stomach", "id": "stomach"}]}
  ]
}
```

- `series`: for your notes only. The series (and so the ending line) comes from `plan.py --series`.
- `fixes`: mis-heard word → correct spelling. Applies to the SRT only; on-screen text is whatever you write.
- `blocks`: the reel, idea by idea, in order.

## The one rule of his reels: one block on screen, always

Every block **comes in** at its `in` time and **leaves 0.10 s before the next block comes in**. There are no gaps
and no overlaps, from the first word to the end. The last block before the ending stays until the call to action
(CTA). Don't write `out`, except to cut a block short on purpose; a block is then empty-screen until the next.

The CTA ("Follow the / Daily Habits series.") is added automatically as the final block. It comes in as he
finishes his last word and holds for the series' `cta_seconds`. Don't write it in the spec.

Aim for a new block every 1.6–3 s, one per spoken idea, as he does (13 blocks in his 33 s intro). A block shorter
than 0.6 s gets a warning: merge it with a neighbour or move its `in`.

## Block kinds

### headline: the default (`lines`)

Big centred Baskerville lines over the gradient: **line 1 cream, the rest coral**. They're auto-sized to fit
900 px, 92 px max, so short lines come out big.

| field | meaning |
|---|---|
| `lines` | 1–3 lines. Each is a string, or `["text", "cream"\|"coral"]` to override the colour. Two lines is his usual. |
| `lead` | Optional small cream line (44 px) above, for a hook that runs into the headline: `"Your gut reacts to"`. |
| `swash` | `true`: a coral smile-curve under the block that draws itself in. Use once, on the hook. |
| `arcs` | `true`: three coral arcs ripple out from the end of the last line. For "too", "also", knock-on effects. |
| `strike` | `{"line": 2, "at": "jargon"}`: a cream line strikes through that line (1-based; default the last) at `at`, drawn left to right. For "no …", "not …", myths. |
| `size` | Force a size in px. Rarely needed. |

**Writing headlines.** Paraphrase into his punchy written voice. Don't transcribe:

- "Your gut health is influenced by more than what you eat" → lead "Your gut reacts to" + "more than / what you eat."
- "we'll break down your daily habits" → "Your daily habits, / broken down."

End a finished thought with a full stop. Let line 1 run into line 2 ("Sometimes, / better gut health" → next block
"starts with improving / your lifestyle."). Keep each line ≤ 20 characters, so the size stays above about 75 px.

### caption: under 3D illustrations (`caption` + `illus`)

When he **lists things**, or names something you can picture, use 1–2 small cream lines low on the gradient, with
3D illustrations standing on the desk above them. Each illustration pops up as he says its word.

| field | meaning |
|---|---|
| `caption` | 1–3 lines, all cream, 54–58 px. Lists become "Sleep. Stress. / Movement. Hydration." |
| `illus` | 1–4 illustrations, left to right, each `{"name": ..., "at": <time ref>, "size": px, "id": ..., "dy": px}`. |

### side: illustration left, text right (`side` + `illus`)

His layout for an explanation that sits next to one object. It has 2–4 lines on the right (first cream, rest
coral) and one illustration on the left.

| field | meaning |
|---|---|
| `side` | 2–4 lines, 57 px, centred at x 702. Keep each line ≤ 16 characters. |
| `illus` | One illustration (as above). |

## Illustrations

Each entry takes exactly one of:

- `"name"`: a bundled illustration in `assets/illus/`. `stomach` is **his own** drawing (use it for the gut,
  digestion, the body inside). The 3D ones are listed below.
- `"emoji"`: any emoji, as the character (`"🥦"`) or its Unicode name (`"broccoli"`). It's looked up in the full
  Fluent 3D set that `setup.sh` downloads (`~/.cache/meetedit/fluent-emoji-3d`).
- `"image"`: a PNG with transparency (path absolute or relative to the spec), for the user's own art. Used as is.

The 3D emoji get his muted, clay-like finish automatically. His own art is left untouched.

Options:

- `at`: when it pops (a time reference; default: with the block, 0.12 s apart).
- `size`: height in px (default 320/280/240/230 for 1/2/3/4 items; 290 in a side block).
- `dy`: nudge down (+) or up (−).
- `id`: the same `id` in back-to-back blocks makes the illustration **glide** to its new place instead of popping
  again, as his stomach does from caption → caption → side.

Bundled 3D names: alarm-clock, anxious-face, apple, avocado, banana, beans, bed, beer, bowl, brain, bread, broccoli,
bulb, burger, calendar, candy, carrot, chart-up, check, cheese, chili, cigarette, clipboard, coffee, cross,
cucumber, dna, doughnut, egg, fire, fries, garlic, ginger, grapes, heart, hourglass, kiwi, leafy-greens, lemon,
lightning, lollipop, lungs, magnifier, mango, meat, microbe, milk, mobile-off, moon, muscle, nauseated-face, onion,
peanuts, phone, pill, pizza, plate, rice, runner, running-shoe, salad, salt, scale, sleeping-face, soft-drink,
spiral, stethoscope, stomach-ache, stopwatch, sun, sweat, syringe, tap-water, tea, test-tube, thermometer,
tired-face, toilet, toilet-paper, tooth, warning, water-drop, watermelon, weight, wine, yoga, zzz.

## Time references (`in`, `out`, `at`)

All times are on the **output** timeline (`plan.json` lists every word with its output time).

| form | meaning |
|---|---|
| `"how you live"` | The start of that spoken phrase (first occurrence), minus 0.06 s for `in`. |
| `{"word": "what's happening", "occ": 1}` | The 2nd occurrence (0-based). |
| `{"word": "begins", "offset": -0.4}` | Offset in seconds; replaces the default −0.06. |
| `{"word": "jargon", "edge": "end"}` | Measured from the end of the word instead. |
| `{"t": 0.05}` or `3.2` | Absolute seconds. |
| `{"shot": 3, "offset": 0.2}` | From the start of a source shot. |
| `"end"` | Speech end. |
| `{"min": [...]}`, `{"max": [...]}` | Earliest or latest of several. |

Words are matched case- and punctuation-insensitively. Numbers appear as Whisper wrote them ("3", not "three").
The first block should come in at `{"t": 0.05}`, so the reel never opens bare.

## Face guard (automatic, never off)

You don't place anything by coordinates, so you can't put text on his face. When he leans down and his keep-out
zone reaches a block, `gfx.py` moves the block down (as far as the Reels safe area allows) and erases any
remainder inside the keep-out zone. `--dry` lists each move as LAYOUT. If a block keeps getting cut, use fewer
lines or a different moment.
