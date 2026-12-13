---
name: meetedit
description: Edit Dr Meet Desai's Instagram reels in his OWN established style, copied exactly from his published reels. That means bold Libre Baskerville headlines (cream line plus coral line) centred over a slate gradient at the bottom, with a coral swash, ripple arcs and strike-throughs. 3D clay-look illustrations pop up on the desk above small captions, and his "— Dr Meet Desai" name tag sits top-left. There's always exactly one caption block on screen, natural footage with hard jump cuts, voice only, and a "Follow the … series." ending. Every series has its own ending line ("Daily Habits" is the first). His face is never covered by graphics, and this is enforced and checked on every frame. Use this skill whenever the user types /meetedit, shares a reel, video or iCloud link to edit for Dr Meet or "Meet", names one of his series such as "Daily Habits", or asks for Meet's captions, illustrations or edits "in his style", even if they don't mention a skill. For Dr Shreeja's reels use /shreejaedit instead.
---

# meetedit: Dr Meet Desai's own reel style

This skill reproduces **his** look exactly, as measured from his published reels. Don't invent a new style, and
don't borrow from `/shreejaedit`. The full measurements (sizes, positions, colours, timings) are in
`references/style-guide.md`. The short version:

- **Picture:**
  - Natural colour, static frames, hard jump cuts.
  - Every second clip punches in to 1.12× so the cuts read.
  - No grain, no whips, no zoom drifts.
- **Gradient:** slate (41,54,58), clear above y 1030 and solid from y 1580. The captions sit on it.
- **Name tag:** "— Dr Meet Desai" top-left, with a coral dash and cream Baskerville, always on.
- **Blocks:** exactly **one on screen at a time**, back to back from the first frame to the end.
  - **headline:** large Libre Baskerville Bold, tracked +0.05 em. Line 1 is cream, line 2 coral. Extras: a small lead line, a coral swash, ripple arcs, a strike-through.
  - **caption:** small cream lines low on the gradient, under 3D illustrations that pop up on the desk as he names them.
  - **side:** one illustration on the left, lines on the right.
- **Motion:**
  - Lines fade up 24 px in 0.17 s, 0.07 s apart, and leave in 0.10 s.
  - Illustrations pop from 62% size.
  - The same illustration glides between blocks.
- **Ending:** "Follow the / <Series> series." comes in as he finishes his last word and holds for about 1.2 s over his last shot.
- **Sound:** his voice only, normalised to -14 LUFS. No music, no SFX.
- **Face guard:** graphics never cover his face. The face is tracked on every frame, blocks move below it, and anything left inside the keep-out zone is erased. Every frame is checked twice: once by the renderer, then by an independent detector (`facecheck.py`).

Each episode only supplies `spec.json`: which blocks, with what words, and when. Everything visual is fixed in the
scripts.

## Pipeline

```
SK=<this skill's folder>   WORK=<scratchpad>/<episode>
bash $SK/scripts/setup.sh                                          # once: deps, models, full 3D emoji set
node $SK/scripts/fetch_icloud.js "<share.icloud.com/photos link>" $WORK/dl         # iCloud Photos links
node $SK/scripts/fetch_icloud_drive.js "<icloud.com/iclouddrive link>" $WORK/dl   # iCloud Drive links
python3 $SK/scripts/series.py match "<what the user said>" --skill-dir $SK   # -> series slug, or NONE
python3 $SK/scripts/analyze.py <video> $WORK --skill-dir $SK
python3 $SK/scripts/retext.py $WORK $WORK/corrected.txt                   # Hindi: fix what Whisper misheard
python3 $SK/scripts/plan.py $WORK --series <slug> --skill-dir $SK [--zoom 1.18] [--burned-in 0.52]
python3 $SK/scripts/base.py $WORK
# write $WORK/spec.json (words + output times are in $WORK/plan.json)
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --dry
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --preview 0.5,2.5,5,...
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT        # must end with FACE GUARD PASSED
python3 $SK/scripts/facecheck.py $WORK $OUT                   # must say FACE CHECK PASSED
python3 $SK/scripts/qa.py $WORK $OUT
```

**Always pass `--skill-dir $SK` to `analyze.py`, `plan.py` and `series.py`.** That's how they find Meet's series
registry.

**Timing:** a 35-second reel takes about 10–15 minutes on a CPU. Cleaning burned-in graphics adds about 3 minutes.
Run `analyze.py`, `base.py` and the final render in the background.

`base.py` doesn't need the spec, so you can write the spec while it runs.

## Steps

### 0. Environment

Run `scripts/setup.sh`. It installs the speech models, torchvision (person matte) and the full Fluent 3D emoji set
from npm.

In a Claude cloud session, the "Claude" environment allows the iCloud and model-download hosts. If the proxy refuses
a host, `references/setup.md` lists which ones are needed. Never work around a block with direct iCloud API calls.

### 1. Video

- **iCloud Drive links (`icloud.com/iclouddrive/...`):** use `fetch_icloud_drive.js`.
- **iCloud Photos links (`share.icloud.com/photos/...`):** use `fetch_icloud.js`. Extract a `.zip` with
  `python3 -I -m zipfile -e`.
- **Uploads:** use them directly.

**Raw footage is best.** If the video is already one of his finished reels, with captions, illustrations and the
name tag burned in:

- Tell the user and ask whether a raw export exists.
- If not, continue with `plan.py --burned-in 0.52`. That's the fraction of the frame height where his old captions
  begin.
- `base.py` then paints out the old name tag and rebuilds the lower part of each shot from frames where it's clear
  (its own captions, swashes and illustrations are removed). It notices his gradient is already in the picture and
  doesn't add it twice.
- Check a few frames of `base.mp4`. Faint ghosts that remain sit under the new blocks.

### 2. Series → ending line

- `series.py match "<the user's words>" --skill-dir $SK` maps "daily habits", "daily habit series" and similar to
  `daily-habits`.
- **No series named:** ask which series this is (offer the registered ones and "none").
- **New series:** see "Adding a series" below.
- **No series:** `--series none` ends on his last word.

### 3. Analyse and plan

`analyze.py` prints the numbered word list with shot numbers. `plan.py` tightens the pauses, alternates the
punch-ins, extends the last shot for the CTA, and writes `plan.json`, which holds every word with its **output**
time. Read both before writing the spec.

- **Reframing:** in his reels his face is about 340 px wide with its centre a third of the way down. If he sits
  smaller in the new footage (`faces.json` widths under ~300 px), pass `plan.py --zoom` (about 340 ÷ his face
  width, typically 1.1–1.2). `base.py` crops from the full-resolution original, so a 1440×2560 source zooms up to
  1.33× without softening.
- **One awkward shot** (a wide, angled over-the-shoulder opener, a hand over his face, false face boxes on a
  painting): recompose just that shot with `plan.py --shot-frame SHOT:ZOOM:CX,CY,FW:XPOS`, where CX,CY is his face
  centre and FW its width in 1080-wide source pixels, read off a frame. Example: `0:1.55:585,800,170:0.42`. The
  face guard then trusts that point over the detector for that shot. Check that the name tag stays visible.
  A tilted look is usually perspective (the desk is diagonal), not roll, so a tighter crop fixes it, not a rotation.
- **Lighting:** `base.py` measures his face in every clip and brings it gently towards his reels' brightness
  (log line `light: ...`). Nothing to set. Big problems (a blown-out window, mixed colour light) can't be fixed
  here, so mention them to the user.
- **Hindi / Hinglish speech:** `analyze.py` transcribes Hindi in 3–9 s chunks cut at his pauses (one long pass
  drifts and collapses), and decodes as English any chunk Whisper's language ID hears as English (he switches
  for whole sentences). Whisper still mishears Hinglish ("दुकाल" for दुकान, "बौवल दुम्मुमेंस" for bowel
  movements), and the SRT should show what he said. So read the chunks `analyze.py` printed, write
  `corrected.txt` (one line per chunk: `START END<tab>text`, Hindi in Devanagari, his English words in Latin, with
  punctuation), and run `retext.py $WORK corrected.txt` **before** `plan.py`. It keeps Whisper's timings and
  writes the corrected words. Leave out a word you can't make out rather than guess it.
  Spec time references can use the corrected words (`"in": "रिपोर्ट"`), or `{"t": seconds}` from
  `plan.json`. The on-screen blocks stay in his English written voice (as in his reels). Hindi words, such as a
  series name, render in Noto Serif Devanagari Bold, matched to the Baskerville.
- **Long takes:** `plan.py` splits any take over 5 s with no pause to cut at (`--max-clip`). The split falls at a
  word gap and removes nothing, so long explanations keep his 2–3 s punch-in rhythm.

### 4. spec.json

Read `references/graphics-spec.md` and copy the shape of `examples/daily-habits-ep1-spec.json`, which is his intro
episode re-created block for block.

- **One block per spoken idea, back to back.** Aim for a new block every 1.6–3 s. The first starts at
  `{"t": 0.05}`. Don't write the CTA; it's added automatically.
- **Headlines** are the default. Paraphrase into his short written voice, as in his reels: a cream line, then a
  coral line that lands the point.
  - Put a `swash` on the hook.
  - Add `arcs` for "too/also".
  - Add a `strike` for "no …" or "not …".
- **Captions with illustrations:** use these whenever he lists things or names something you can picture (foods,
  sleep, stress, organs).
  - Each illustration pops `at` its word.
  - Use `stomach` (his own drawing) for the gut.
  - Reuse an `id` so it glides through consecutive blocks.
- **Side** blocks: for a two- or three-line explanation next to one object.
- Spell-fix mis-heard words for the SRT with `fixes`. Never change what was said.

### 5. Render and verify

1. **Dry run:** `gfx --dry` must show no `spec error`. Fix the warnings, such as blocks under 0.6 s or a missing
   illustration. LAYOUT lines show blocks moved below his face; that's the guard working.
2. **Previews:** take `--preview` stills inside each block and during the CTA, then *look* at `previews.jpg`.
   Check that:
   - text is centred and readable;
   - illustrations stand on the desk;
   - nothing touches his face;
   - no old captions show through.
3. **Full render:**
   - The log must end with `FACE GUARD PASSED`.
   - Then `facecheck.py` must print `FACE CHECK PASSED`. Look at `facecheck.jpg`.
   - If either fails, don't deliver. Find the block on screen at those times and fix the spec, or report the bug.
4. **QA:** `qa.py` checks duration, -14 LUFS, and that the last frame shows the CTA.

### 6. Deliver

- Send the MP4 (and SRT) with `SendUserFile` using `display: "attach"`.
- Hindi / Hinglish episodes: also send English subtitles. Write `english.txt` (one plain translation per
  spoken sentence; keep his English sentences as said), then run
  `srt_translate.py OUT-captions.srt english.txt OUT-captions-en.srt`.
- Offer 3–5 catchy Instagram captions that hook rather than repeat the script, with 8–15 hashtags including the
  series name.
- Offer tweaks, such as block wording, which moments get illustrations, or cut tightness.

## Adding a series

Meet will have several series. Each one ends with its own "Follow the … series." line, and everything else stays
the same.

1. **Register it.** If the skill is checked into the user's repo at `.claude/skills/meetedit`, register it there.
   Otherwise copy the skill to a writable folder first.
   ```
   python3 $SK/scripts/series.py register --skill-dir $SK --name "Gut Myths" --aliases "gut myths,myth series" \
       --cta "Follow the|Gut Myths series." --cta-seconds 1.2
   ```
   `|` splits the lines. The first is cream and the rest are coral, as in his ending. For a name that is not in
   Latin letters, also pass `--slug` (e.g. `--slug the-gut-reportnama`). A long name reads better on three lines. When the
   name itself starts with "THE", drop the article: `"Follow|THE GUT x रिपोर्टनामा|series."`. The THE GUT x …
   series share that shape.
2. **Persist it.** In the repo, commit and push. Otherwise run `repackage.py SKILL_DIR OUT_DIR` and send the `.skill`
   file for the user to save again.

Never edit a registered series' line casually. Identical endings across a series are the point.

## Per episode vs fixed

| Per episode (spec.json / plan flags) | Fixed house style (scripts) |
|---|---|
| block wording, kind, timing | Libre Baskerville Bold, tracking, outline, shadow, cream/coral/slate |
| which illustrations, when they pop, ids | gradient, positions, sizes, line spacing, name tag |
| swash / arcs / strike placement | the motion (fade-up, pop, glide, draw-on), one block at a time |
| series (and so the CTA line) | hard cuts, punch-in rhythm, natural colour, voice-only -14 LUFS |
| `--burned-in`, `--zoom` (reframe) | the face guard (never optional) |

If the user wants a style change, confirm it should apply to all future episodes. Then edit `gfx.py` and
`references/style-guide.md`, and persist as in "Adding a series" step 2.

## Files

- `scripts/`:
  - `analyze.py`, `plan.py`, `series.py`, `qa.py`: speech, cuts, series, checks.
  - `retext.py`: puts a corrected (Hindi / Hinglish) transcript onto Whisper's word timings.
  - `srt_translate.py`: English subtitles on the timing of the spoken-language SRT.
  - `base.py`: his picture (static frames, punch-ins, hard cuts, burned-in clean-up).
  - `clean.py`: removes graphics already burned into an edited source.
  - `seg.py`: person matte.
  - `common.py`: time references, face track, keep-out zone.
  - `gfx.py`: his graphics and the face guard.
  - `facecheck.py`: the independent face check.
  - `fetch_icloud.js`, `fetch_icloud_drive.js`, `setup.sh`, `repackage.py`.
- `assets/`:
  - `fonts/`: Libre Baskerville and Noto Serif Devanagari Bold, for Hindi words (both OFL).
  - `illus/`: his stomach drawing, plus 87 Fluent 3D illustrations (MIT; see `LICENSES.txt`).
  - `series/<slug>/series.json`: the name, aliases and CTA line.
- `references/`:
  - `graphics-spec.md`: the spec reference. **Read it before writing a spec.**
  - `style-guide.md`: his measured style and the face-guard rules.
  - `setup.md`: hosts and troubleshooting.
- `examples/daily-habits-ep1-spec.json`: his Daily Habits intro, block for block.
