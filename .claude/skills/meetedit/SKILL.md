---
name: meetedit
description: Edit Dr Meet Desai's Instagram reels in his own house style. It re-cuts them into snappy jump cuts with punch-in zooms, adds kinetic Baskerville captions where each word rises in with a coral underline following speech, editorial slate-and-coral motion graphics (counting stats, growing numbered lists, keyword slams, strike-throughs, rings, quotes) with punchy sound effects, and ends every episode of a series on that series' own fixed end card, joined by a coral iris. "Daily Habits" is the first series. Use this skill whenever the user types /meetedit, shares a reel, video or iCloud link to edit for Dr Meet or "Meet", names one of his series such as "Daily Habits", or asks for Meet's captions, motion graphics or snappier cuts "in his style", even if they don't mention a skill. For Dr Shreeja's reels use /shreejaedit instead.
---

# meetedit

Dr Meet Desai's reel style. It shares its editing engine with `/shreejaedit` but has a **different look and motion language**, which is fixed in the scripts:

- **Type:** Libre Baskerville Bold, Regular and Italic. This is the free (OFL) version of the Baskerville used in his own edits.
- **Colours:** warm cream text, coral accents (#DB8E5E), and a deep slate gradient (#0F1C20) rising from the bottom of the frame.
- **Layout ("lower stage"):** Meet sits high in his frame, so graphics live on the desk area (y ≈ 900–1380) and captions sit below at y ≈ 1480. A small "— Dr Meet Desai" brand tag sits top-left.
- **Motion:**
  - **Hook:** big serif words rise from behind a mask as they're said. The last words turn coral italic, and a coral swash underlines them.
  - **Captions:** each word rises in as it's spoken, and a coral underline glides to the active word. Emphasised words are coral italic.
  - **Graphics:** slate editorial cards with a coral rule that draws in. Numbers count up, lists grow row by row, keywords slam in with ghost trails, strike-throughs draw across, rings fill, and quotes unfold.
  - **Ending:** a coral iris closes and then opens onto the series end card.
- **Sound:** a bass thump on the hook and on big moments, clicks for list items, ticks for counters, swipes and a riser into the end card.
- **Audio:** loudness normalised to -14 LUFS.

Don't restyle per episode. Each episode only supplies `spec.json` (what to show, and when). `references/style-guide.md` documents the style for designing new element types.

## Pipeline

```
SK=<this skill's folder>   WORK=<scratchpad>/<episode>
bash $SK/scripts/setup.sh                                          # once: deps + models
node $SK/scripts/fetch_icloud.js "<share.icloud.com/photos link>" $WORK/dl         # iCloud Photos links
node $SK/scripts/fetch_icloud_drive.js "<icloud.com/iclouddrive link>" $WORK/dl   # iCloud Drive links
python3 $SK/scripts/series.py match "<what the user said>"         # -> series slug, or NONE
python3 $SK/scripts/analyze.py <video> $WORK --skill-dir $SK
# write $WORK/spec.json
python3 $SK/scripts/plan.py $WORK --series <slug> --skill-dir $SK
python3 $SK/scripts/base.py $WORK
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --dry
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --preview 2,6,11,...
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT
python3 $SK/scripts/qa.py $WORK $OUT
```

**Always pass `--skill-dir $SK` to `analyze.py` and `plan.py`.** That's how they find *Meet's* series registry. A 40-second reel takes 5–10 minutes on a CPU. Run `analyze.py`, `base.py` and the final render in the background.

## Steps

### 0. Environment

Run `scripts/setup.sh`. In a Claude cloud session the "Claude" environment allows the iCloud Photos, iCloud Drive and model-download hosts. If the proxy refuses a host, `references/setup.md` lists which ones are needed. Never work around a block with direct iCloud API calls.

### 1. Video

- **iCloud Drive links (`icloud.com/iclouddrive/...`):** use `fetch_icloud_drive.js`.
- **iCloud Photos links (`share.icloud.com/photos/...`):** use `fetch_icloud.js`. Extract a `.zip` with `python3 -I -m zipfile -e`.
- **Uploaded or local files:** use them directly.

If the video already has burned-in captions or titles (a finished edit, not raw footage), tell the user: new captions will sit on top of the old ones. Ask for the raw, un-captioned export before doing the full edit.

### 2. Series → end card

- `series.py match "<the user's words>" --skill-dir $SK` maps "daily habits", "daily habit series" and similar to `daily-habits`.
- **No series named:** check analyze's "end card in source" line. If there's no match, ask which series this is (offer the registered ones and "none").
- **New series:** see "Adding a series" below. The series card always replaces any ending in the source and is joined by the coral iris.

### 3. Analyse

`analyze.py` prints the numbered word list with shot numbers. Read it before writing the spec. Fix mis-heard words (names, medical terms) with `captions.fixes`. Never change what was said.

### 4. spec.json

Read `references/graphics-spec.md` and copy the shape of `examples/daily-habits-ep1-spec.json`.

- **`hook`:** the opening line, about 5–10 words over 2–3 lines.
  - Put the payoff words last so they turn coral italic (`accent_from`).
  - Set `kicker` to the series name, for example "Daily Habits". It appears above the hook between two coral dashes.
- **`captions.emphasis`:** 10–20 key terms (habits, organs, numbers, the series' idea). Leave `groups` out unless `--dry` shows a bad split.
- **`elements`:** one graphic per idea, timed to its words. Pick types that fit the content:
  - **stat:** a number, which counts up.
  - **list:** an enumeration, with rows that grow as each item is said.
  - **chips:** quick tags with emoji.
  - **keyword:** one punchy phrase, which slams in.
  - **strike:** "not this", crossed out on the word.
  - **ring:** a percentage or progress.
  - **quote:** the takeaway line at the end.
  - **timeline:** a sequence.
  - **name_tag:** a top-left lower third, used once.
  - **image:** a transparent PNG the user supplies, such as a 3D stomach or an apple like in his own edits.

  Graphics go on the stage at y ≈ 1110 by default. Only one graphic at a time, with breathing gaps. Nothing during the hook.

### 5–7. Plan, render, QA

- **Plan and base:** run `plan.py` and `base.py`. `--wide-entry N` keeps shot N's first clip uncropped.
- **Dry run:** `gfx --dry` must show no SPEC ERROR, and every WARNING (overlaps, face coverage, caption band) must be fixed or knowingly accepted.
- **Previews:** `--preview` at one time inside each element. *Look* at `previews.jpg`: the face must be clear, nothing clipped, captions readable.
- **Render and QA:** do the full render, then `qa.py`. Duration, -14 LUFS, and the last frame must **MATCH** the series card.

### 8. Deliver

- Send the MP4 (and SRT) with `SendUserFile` using `display: "attach"`.
- Offer 3–5 catchy Instagram captions that hook rather than repeat the script, with 8–15 hashtags including the series name.
- Offer tweaks: emphasis, graphics, cut tightness.

## Adding a series

Meet will have several series, and each one ends on its own fixed card.

1. **Get the card.** Either:
   - the user's own image (any 9:16 PNG or JPG), or
   - `$WORK/endcard_detected.png`, if analyze found a static end card in the source, or
   - a new card made in Meet's style:
     ```
     python3 $SK/scripts/make_endcard.py card.png --title "Series Name" --kicker "A gut health series" --cta "Follow for the next episode"
     ```
     Show it to the user before registering it.
2. **Register it.** If the skill is checked into the user's repo at `.claude/skills/meetedit`, register it there and commit and push. Otherwise copy the skill to a writable folder first.
   ```
   python3 $SK/scripts/series.py register --skill-dir $SK --name "Series Name" --aliases "short name,other phrasing" --image card.png --hold 2.2
   ```
3. **Persist it.** In the repo, commit and push. Otherwise run `repackage.py` and send the `.skill` file for the user to save again.

Never regenerate or edit a registered card. Identical endings across a series are the point.

## Per episode vs fixed

| Per episode (spec.json / plan flags) | Fixed house style (scripts) |
|---|---|
| hook words, kicker, caption emphasis | Libre Baskerville, cream/coral/slate palette, gradient, brand tag |
| which graphics, their text and timing | element designs, mask-rise / slam / swing motion, SFX |
| series (and so the end card) | the series card image and hold, the coral iris |
| `--wide-shots` / `--wide-entry` | punch-in levels, cut rhythm, grade, -14 LUFS |

If the user wants a style change, confirm it should apply to all future episodes. Then edit the scripts and `references/style-guide.md`, and persist as in "Adding a series" step 3.

## Files

- `scripts/`:
  - `analyze.py`, `plan.py`, `base.py`, `series.py`, `qa.py`, `common.py`: the shared engine.
  - `gfx.py`: Meet's renderer.
  - `make_endcard.py`: the series card designer.
  - `fetch_icloud.js`, `fetch_icloud_drive.js`, `setup.sh`, `repackage.py`.
- `assets/fonts/`: Libre Baskerville (OFL).
- `assets/series/<slug>/`: `series.json` and `endcard.png`.
- `references/graphics-spec.md`: the spec reference. **Read it before writing a spec.** `references/style-guide.md` covers the house style, and `references/setup.md` covers hosts and troubleshooting.
- `examples/daily-habits-ep1-spec.json`: the Daily Habits intro episode.
