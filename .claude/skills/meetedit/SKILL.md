---
name: meetedit
description: Edit Dr Meet Desai's Instagram reels in his own "Editorial Depth" house style. It re-cuts them into snappy jump cuts with a warm film grade and whip transitions. Giant Baskerville titles stand BEHIND him via person segmentation, magazine style. Editorial captions have ghost words that light up as he speaks, and type-on index lists, tickers, strike-throughs and pull quotes sit on a dark page with typewriter, boom and pen sound effects. Every episode of a series ends with a snapshot that becomes a photo print and slides away to that series' own fixed end card. His face is never covered by graphics, and this is enforced and checked on every frame. "Daily Habits" is the first series. Use this skill whenever the user types /meetedit, shares a reel, video or iCloud link to edit for Dr Meet or "Meet", names one of his series such as "Daily Habits", or asks for Meet's captions, motion graphics or snappier cuts "in his style", even if they don't mention a skill. For Dr Shreeja's reels use /shreejaedit instead.
---

# meetedit: Editorial Depth

Dr Meet Desai's reel style. It shares the speech and cut engine with `/shreejaedit`, but the **look is completely different**. Meet's style is a magazine laid over cinema footage. It has no cards, pills, chips, emoji or pop-ins.

- **Depth titles:** giant Libre Baskerville words stand *behind* Meet, above his head like a magazine masthead. His head and shoulders pass in front of them (person segmentation).
- **Picture:** a warm film grade, fine grain and a vignette. Jump cuts alternate wide and close with a slow drift. Shot changes are whip pans with motion blur.
- **Page:** a warm-ink page rises from the bottom. Captions and graphics sit on it in one left-aligned editorial column.
- **Captions:**
  - 1–2 line blocks with a coral column rule.
  - Upcoming words wait as faint ghosts and light up as he says them.
  - Key terms turn coral bold italic.
- **Graphics:**
  - **index:** a numbered index that types itself out behind a coral caret.
  - **ticker:** a conveyor of big serif words.
  - **strike:** a phrase scribbled out with a coral pen.
  - **quote:** a hanging-quote pull quote.
  - **stat:** a counting number.
  - **label:** a spaced-caps kicker.
  - **image:** a photo print.
- **Ending:** a shutter click freezes the last frame. It shrinks into a cream-bordered photo print, tilts and slides away, revealing the series' fixed end card.
- **Sound:** a low boom for depth titles, typewriter keys, a pen scratch, whooshes and a shutter. The mix is normalised to -14 LUFS.
- **Face guard:** graphics never cover Meet's face. The face is tracked on every frame, graphics are laid out below it, and anything inside the face zone is erased. Every frame is checked twice, once by the renderer and once by an independent detector (`facecheck.py`).

Don't restyle per episode. Each episode only supplies `spec.json` (what to show, and when). `references/style-guide.md` documents the style and the face-guard rules.

## Pipeline

```
SK=<this skill's folder>   WORK=<scratchpad>/<episode>
bash $SK/scripts/setup.sh                                          # once: deps + models
node $SK/scripts/fetch_icloud.js "<share.icloud.com/photos link>" $WORK/dl         # iCloud Photos links
node $SK/scripts/fetch_icloud_drive.js "<icloud.com/iclouddrive link>" $WORK/dl   # iCloud Drive links
python3 $SK/scripts/series.py match "<what the user said>" --skill-dir $SK   # -> series slug, or NONE
python3 $SK/scripts/analyze.py <video> $WORK --skill-dir $SK
python3 $SK/scripts/plan.py $WORK --series <slug> --skill-dir $SK [--burned-in 0.585]
# write $WORK/spec.json (words + output times are in $WORK/plan.json)
python3 $SK/scripts/base.py $WORK --spec $WORK/spec.json
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --dry
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --preview 0.5,4,9,...
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT        # must end with FACE GUARD PASSED
python3 $SK/scripts/facecheck.py $WORK $OUT                   # must say FACE CHECK PASSED
python3 $SK/scripts/qa.py $WORK $OUT
```

**Always pass `--skill-dir $SK` to `analyze.py` and `plan.py`.** That's how they find *Meet's* series registry.

**Timing:** a 35-second reel takes about 10–15 minutes on a CPU. Run `analyze.py`, `base.py` and the final render in the background.

**Order matters:** write the spec **before** `base.py`, because clips under depth titles are reframed wide for headroom. Re-run `base.py` whenever mastheads are added or moved.

## Steps

### 0. Environment

Run `scripts/setup.sh`. It installs torchvision for person segmentation, alongside the speech models.

In a Claude cloud session, the "Claude" environment allows the iCloud Photos, iCloud Drive and model-download hosts. If the proxy refuses a host, `references/setup.md` lists which ones are needed. Never work around a block with direct iCloud API calls.

### 1. Video

- **iCloud Drive links (`icloud.com/iclouddrive/...`):** use `fetch_icloud_drive.js`.
- **iCloud Photos links (`share.icloud.com/photos/...`):** use `fetch_icloud.js`. Extract a `.zip` with `python3 -I -m zipfile -e`.
- **Uploads:** use them directly.

**Raw footage is best.** If the video is already an edit with burned-in captions or graphics:

- Tell the user and ask whether a raw export exists.
- If not, continue with `plan.py --burned-in <fraction>`, where the fraction is how far down the frame the old captions and graphics start; 0.585 for his usual layout. Look at a few frames to check it.
- This makes the page opaque over that band and paints out static overlays such as his corner name tag.

### 2. Series → end card

- `series.py match "<the user's words>" --skill-dir $SK` maps "daily habits", "daily habit series" and similar to `daily-habits`.
- **No series named:** check analyze's "end card in source" line. If there's no match, ask which series this is (offer the registered ones and "none").
- **New series:** see "Adding a series" below.

### 3. Analyse and plan

`analyze.py` prints the numbered word list with shot numbers. `plan.py` prints the clips, and `plan.json` holds every word with its **output** time.

Read both before writing the spec. Fix mis-heard words (names, medical terms) with `captions.fixes`. Never change what was said.

### 4. spec.json

Read `references/graphics-spec.md` and copy the shape of `examples/daily-habits-ep1-spec.json`.

- **Mastheads (3–5 per reel):** the hook word, the series idea, one or two key nouns, and the final word.
  - Use single words of 4–7 letters.
  - Each must end before the next shot change.
  - If a masthead says the first word ("What?"), set `captions.skip`.
- **Front elements (one at a time, with breathing gaps):** pick the type that fits the content.
  - **index:** a list he names.
  - **ticker:** a fast run of items.
  - **strike:** "not this".
  - **stat:** a number.
  - **quote:** the takeaway at the end.
  - **label:** series or episode kicker during the opening.
  - **image:** the user's PNG.
- **`captions.emphasis`:** 10–20 key terms. Leave `groups` out unless `--dry` shows a bad split.

### 5. Render and verify

1. **Base:** `base.py --spec`.
2. **Dry run:** `gfx --dry` must show no `spec error`. Every WARNING must be fixed or knowingly accepted: front elements overlapping, a masthead over a whip, too little headroom, an item wider than its column. A front element that can't fit below his face is a hard error, so shorten it or move it.
3. **Previews:** `--preview` at one time inside each element and at 32.2/32.6/33-style points in the ending. *Look* at `previews.jpg`: titles readable behind his head, nothing clipped, captions legible, face clear.
4. **Full render:**
   - The log must end with `FACE GUARD PASSED`.
   - Then `facecheck.py` must print `FACE CHECK PASSED`. Look at `facecheck.jpg`.
   - If either fails, do not deliver. Find the element and fix the spec, or report the bug.
5. **QA:** `qa.py` checks duration and -14 LUFS, and that the last frame **MATCHES** the series card.

### 6. Deliver

- Send the MP4 (and SRT) with `SendUserFile` using `display: "attach"`.
- Offer 3–5 catchy Instagram captions that hook rather than repeat the script, with 8–15 hashtags including the series name.
- Offer tweaks: which words become mastheads, emphasis, graphics, cut tightness.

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
2. **Register it.** If the skill is checked into the user's repo at `.claude/skills/meetedit`, register it there. Otherwise copy the skill to a writable folder first.
   ```
   python3 $SK/scripts/series.py register --skill-dir $SK --name "Series Name" --aliases "short name,other phrasing" --image card.png --hold 2.2
   ```
3. **Persist it.** In the repo, commit and push. Otherwise run `repackage.py` and send the `.skill` file for the user to save again.

Never regenerate or edit a registered card. Identical endings across a series are the point. Keep the hold at 2 s or more, because the photo-print transition uses the first ~1.1 s.

## Per episode vs fixed

| Per episode (spec.json / plan flags) | Fixed house style (scripts) |
|---|---|
| which words become mastheads, caption emphasis and skip | Libre Baskerville, cream/coral/ink palette, the page, column layout |
| which front graphics, their text and timing | element designs, type-on / rise / wipe motion, SFX |
| series (and so the end card) | the series card image and hold, the snapshot ending |
| `--burned-in`, `--wide-shots` / `--wide-entry` | grade, grain, whips, framing rhythm, -14 LUFS |
| | the face guard (never optional) |

If the user wants a style change, confirm it should apply to all future episodes. Then edit the scripts and `references/style-guide.md`, and persist as in "Adding a series" step 3.

## Files

- `scripts/`:
  - `analyze.py`, `plan.py`, `series.py`, `qa.py`: the shared engine.
  - `common.py`: time references, face track, keep-out zone.
  - `base.py`: Meet's picture (grade, grain, whips, framing.json, overlay clean-up).
  - `seg.py`: person segmentation.
  - `gfx.py`: Meet's compositor and face guard.
  - `facecheck.py`: the independent face check.
  - `make_endcard.py`: the series card designer.
  - `fetch_icloud.js`, `fetch_icloud_drive.js`, `setup.sh`, `repackage.py`.
- `assets/fonts/`: Libre Baskerville (OFL).
- `assets/series/<slug>/`: `series.json` and `endcard.png`.
- `references/`:
  - `graphics-spec.md`: the spec reference. **Read it before writing a spec.**
  - `style-guide.md`: the house style and face-guard rules.
  - `setup.md`: hosts and troubleshooting.
- `examples/daily-habits-ep1-spec.json`: the Daily Habits intro episode.
