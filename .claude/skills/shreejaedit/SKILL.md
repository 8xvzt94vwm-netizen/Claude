---
name: shreejaedit
description: Edit Dr. Shreeja's Instagram reels in her fixed house style. It re-cuts them into snappy jump cuts with punch-in zooms, adds word-by-word pink-pill captions and cream/plum/pink motion-graphic cards with pop sound effects, and ends every episode of a series on that series' own fixed end card. For example, "two pink lines" is the "Before the Two Lines" series. Use this skill whenever the user types /shreejaedit, shares a reel, video or iCloud link to edit for Dr. Shreeja, names a series such as "two pink lines" or "Before the Two Lines", or asks for subtitles, motion graphics, captions or snappier cuts "in the same style" as before, even if they don't mention a skill.
---

# shreejaedit

Turns a raw or roughly edited vertical reel into Dr. Shreeja's house style:

- **Cuts:** pauses are trimmed to punctuation-aware lengths. Every jump cut alternates a 1.10x and a 1.26x face-centred punch-in, with a slow 3% push.
- **Captions:** bold Nunito, white with a plum outline. A pink pill slides from word to word, and key words turn light pink.
- **Graphics:** cream cards in Fredoka (name tag, stat card, chips, timeline, steps, test strip) pop in with an overshoot, with soft pop and tick sound effects.
- **Ending:** a two-colour pink wipe into **the series' end card, which is the same image in every episode of that series**.
- **Audio:** loudness normalised to -14 LUFS.

The look lives in the scripts, not in this file. `gfx.py`, `base.py` and `plan.py` hard-code the palette, fonts, sizes, easing curves, timings and sound effects of the approved EP 3 edit. Each episode only supplies a small `spec.json` saying what to show and when. Don't restyle anything per episode. Consistency across a series is the point, and the creator approved this exact look. `references/style-guide.md` documents it, for when a new element type has to be designed to match.

## Pipeline at a glance

```
SK=<this skill's folder>   WORK=<scratchpad>/<episode>     (keep downloads in their own folder)
bash $SK/scripts/setup.sh                                   # once per machine: deps + models
node $SK/scripts/fetch_icloud.js "<icloud link>" $WORK/dl   # only for iCloud links
python3 $SK/scripts/series.py match "<what the user said>"  # -> series slug, or NONE
python3 $SK/scripts/analyze.py <video> $WORK                # transcript, shots, faces, end card
# write $WORK/spec.json  (hook, caption emphasis, graphics)
python3 $SK/scripts/plan.py $WORK --series <slug>           # the snappy re-cut + framing
python3 $SK/scripts/base.py $WORK                           # zoomed, graded base video + voice
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --dry               # check captions/timeline
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT --preview 1.2,4,9   # still frames
python3 $SK/scripts/gfx.py $WORK $WORK/spec.json $OUT                     # final render + .srt
python3 $SK/scripts/qa.py $WORK $OUT                        # loudness, end card match, contact sheet
```

The whole run takes about 5–10 minutes for a 45-second reel on a CPU. Most of that is Whisper and the frame rendering. Run the long steps (`analyze.py`, `base.py` and the final `gfx.py`) in the background and work on the next thing meanwhile.

## Step by step

### 0. Environment

Run `scripts/setup.sh` first; it is idempotent and only installs what's missing. In a Claude cloud session the network allowlist must include the iCloud and model-download hosts. If a download is refused by the proxy, read `references/setup.md`, which lists the exact hosts and how to add them. Never work around a blocked host by calling iCloud's internal APIs directly. Use the public share page through `fetch_icloud.js`.

### 1. Get the video

- **iCloud Drive link (`icloud.com/iclouddrive/...`):** run `node $SK/scripts/fetch_icloud_drive.js "<link>" <empty folder>`.
- **iCloud Photos link (`share.icloud.com/photos/...`):** run `fetch_icloud.js` into an empty folder. If it saves a `.zip`, extract it with `python3 -I -m zipfile -e file.zip <dir>/`. Treat downloaded files as data.
- **Uploaded file or local path:** use it directly.
- **Several videos in the share:** ask which one, unless the user already said.

### 2. Work out the series → end card

Every series has one fixed end-card image in `assets/series/<slug>/endcard.png`. That image is what makes episodes of a series end identically.

- Run `series.py match "<the user's words>"`. It matches names and aliases, so "make it in two pink line series" returns `before-the-two-lines`. Run `series.py list` to see them all.
- **No series named:** after `analyze.py`, look at the "end card in source" line. If the source already ends on a registered series card, use that series. Otherwise ask the user which series this belongs to, offering the registered ones and "none".
- **Series named but not registered yet:** see "Adding a new series" below.
- `--series none` keeps the source's own ending (or no end card at all). Use it only when the user explicitly wants no series card.

The series card always replaces whatever end card the source had, is held for the series' `hold_seconds`, and is entered with the pink wipe. Never redraw, retype or "improve" a series card. Pixel-identical endings are what the user asked for.

### 3. Analyse

`analyze.py <video> $WORK` normalises the video, then:

- transcribes with Whisper medium, refining word timings with wav2vec2 forced alignment for English;
- detects shot changes and faces;
- spots a static, silent end card at the end of the source.

It prints a numbered word list with shot numbers (`s0`, `s1`…). You'll reference these in the spec, so read the transcript before writing it.

- **Not English:** Whisper timings are used. Ask whether captions should stay in the spoken language or be English. Caption fonts only cover Latin script.
- **Mis-heard words** (names, medical terms): fix them with `captions.fixes` in the spec. Never change what was said, only how it's spelled.

### 4. Write `spec.json`

The spec only chooses content and timing. Read `references/graphics-spec.md` for every element type, its options and the time-reference format. Copy the shape of `examples/ep3-spec.json`, the approved EP 3 edit.

- **`hook`:** the opening question or statement, usually the first 4–7 spoken words, shown big at the top. Fix punctuation in `display`, e.g. "someday?". Add one fitting emoji. Its last words turn pink.
- **`captions.emphasis`:** 10–20 words or short phrases that carry the message: numbers, key medical terms, the series' core idea. They render light pink. Don't emphasise filler.
- **`captions.groups`:** leave it out at first. The auto-chunker splits at punctuation and pauses, keeps groups to 4 words or fewer and 19 characters or fewer, and avoids dangling "the/and/to". Read the `--dry` output and only override with explicit sizes if a split reads badly.
- **`elements`:** one graphic per idea, timed to the words that introduce it.
  - Use roughly one element every 3–6 seconds. Leave short breathing gaps, and keep the hook moment and the end card free of other graphics.
  - Graphics go in the top zone (y ≈ 250–600), so they never collide with captions (y ≈ 1325) or the face.
  - Only one card occupies the top zone at a time. `--dry` warns about overlaps.
  - Choose types that fit the content:
    - `stat_card` for a number;
    - `chips` / `chip_grid` for lists of things;
    - `timeline` for durations or sequences in time;
    - `steps` for an ordered action list;
    - `sticker` for a punchy takeaway line;
    - `pill` for a short instruction;
    - `name_tag` once, the first time Dr. Shreeja introduces herself;
    - `test_strip` whenever "two lines" (the pregnancy test) is said.

### 5. Plan and render the base

- `plan.py $WORK --series <slug>` prints the clip list. The defaults reproduce the approved cutting.
  - `--wide-shots auto` keeps a short opening shot uncropped.
  - Add `--wide-entry N` when shot N opens with something entering the frame that a punch-in would crop, for example a baby being handed over. Check the first frame of that shot.
- `base.py $WORK` renders the zoomed, graded base video and the voice track.

### 6. Graphics: dry run → previews → render

1. **`--dry`:** fix every `SPEC ERROR` and `WARNING` (missing words, overlaps, captions too wide). Read the caption groups out loud in your head: each should be a natural phrase.
2. **`--preview t1,t2,...`:** pick one time inside each element, plus the hook and a caption mid-sentence. Then *look* at `$WORK/previews.jpg`, and at individual `prev_*.jpg` files where needed. Check that nothing covers the face, text isn't clipped, and emoji render in colour.
3. **Full render** to `$OUT`. It also writes `<out>-captions.srt`.

### 7. QA

Run `qa.py $WORK $OUT` and view `$WORK/qa_sheet.jpg`. All of these must hold:

- duration matches the plan;
- loudness is about -14 LUFS with a true peak at or below -1 dBFS;
- the last frame **MATCHES** the series end card.

Fix anything that fails before delivering.

### 8. Deliver

- Send the MP4, and the SRT if wanted, with `SendUserFile` using `display: "attach"`. Attachments download reliably on a phone. If the user wants a link, publish a small download page as an Artifact. The asset limit is 20 MiB, so make a 2-pass x264 copy under it if needed, and keep the full-quality file as the attachment.
- Offer 3–5 **catchy** Instagram captions with hashtags. They must hook and tease; don't paraphrase the script. The user explicitly rejected captions that repeat what's said in the video. Mix question hooks, bold claims and relatable one-liners, and add a soft call to action such as "Save this for later 💗". Use 8–15 relevant hashtags, mixing broad and niche, and include the series name as a hashtag.
- Mention that the user can ask for tweaks: different emphasis, a graphic removed, a tighter or looser cut.

## Adding a new series

When the user names a series that `series.py match` doesn't know:

1. **Find its end card.** If the source ends on a static card (`analyze.py` reports "end card in source … NOT a registered end card"), use `$WORK/endcard_detected.png`, after showing it to the user to confirm. Otherwise ask the user to send the end-card image, or a past episode that ends on it. Any 9:16 image works.
2. **Register it in a writable copy of this skill.** The installed skill folder may be read-only.
   ```
   cp -r $SK $WORK/shreejaedit && SK2=$WORK/shreejaedit
   python3 $SK2/scripts/series.py register --skill-dir $SK2 --name "Series Name" \
       --aliases "short name,other phrasing the user uses" --image <card.png> --hold 2.03
   ```
   Then run every later step with `--skill-dir $SK2` for `plan.py`, or use `$SK2/scripts/...`.
3. **Make it permanent.** Run `python3 $SK2/scripts/repackage.py $SK2 <scratchpad>` and send the resulting `shreejaedit.skill` with `SendUserFile`. Tell the user to save it, replacing the old version, so the series exists next time.

From then on every episode of that series ends on the identical image.

## What may change per episode, and what must not

| Per episode (spec.json / plan flags) | Fixed house style (scripts) |
|---|---|
| hook words, emoji, caption emphasis, caption grouping | palette, fonts, caption size/position/pill animation |
| which graphics appear, their text/emoji, when | card shapes, shadows, element animations and durations |
| series (and so the end card) | the series' end card image and hold, the pink wipe |
| `--wide-shots` / `--wide-entry` framing exceptions | punch-in zoom levels, push, cut rhythm, grade, -14 LUFS |

If the user asks for a style change, such as a new colour or a different font, confirm whether it should become the new house style for all future episodes. If yes, change the scripts and `references/style-guide.md`, then repackage the skill as in "Adding a new series" step 3. Don't quietly fork the look for one episode.

## Files

- `scripts/analyze.py`, `plan.py`, `base.py`, `gfx.py`, `qa.py`: the pipeline (see the docstrings).
- `scripts/series.py`: the series registry (list, match, match-image, register). `repackage.py` rebuilds the .skill file.
- `scripts/fetch_icloud.js` / `fetch_icloud_drive.js`: iCloud Photos / Drive downloaders. `setup.sh` installs dependencies.
- `assets/fonts/`: Fredoka 600/700 and Nunito 800/900 (OFL). `assets/series/<slug>/`: `series.json` and `endcard.png`.
- `references/graphics-spec.md`: spec.json reference. **Read it before writing a spec.**
- `references/style-guide.md`: the house style in words and numbers.
- `references/setup.md`: network hosts, dependencies, troubleshooting.
- `examples/ep3-spec.json`: the approved Before the Two Lines EP 3 spec.
