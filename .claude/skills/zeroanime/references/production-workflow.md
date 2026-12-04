# Zeroanime production workflow

Use [the motion handbook](motion-animation-handbook.md) as the art and animation authority. This workflow turns that reference into a repeatable set of production files. The locked models, camera, animation evidence, and final sequence should be usable by another animator picking up the project.

## From one sentence to production files

1. **Brief and inventory.** Write a short `brief.md` containing the requested action, inferred details, tone, duration, the intended read, and a cast, object, set and effects list. Derive the silhouette and prop views needed at the broad shot level before drawing. Choose one clear emotional or physical change.
2. **Lock the look and art.** Create image or vector sheets, saved artwork and a style frame. Put light, camera, dimension, and material notes in the corresponding sheets. Record hashes in `production.json` and run the asset check. Use a unique project folder and keep later revisions alongside the source art where useful.
3. **Board and proof.** Save a shot plan with a contiguous frame range per cut and a grid of the key poses. Render a short proof of the hardest motion and a cut between two views. Fix visible scale, attachment, hand and prop mismatches first. Render the final sequence from the corrected assets.
4. **Reference and composite.** Fill in the motion evidence while planning and animating. Review each source as motion, compare the frame-indexed result, and correct mismatches within the shot's timing. Carry cuts, audio and caption cues through the export.
5. **Deliver and verify.** Open the encoded MP4. Check view consistency, full-speed performance, and the quiet opening and end holds. Verify codec, dimensions, frame rate, exact frame count, and audio policy with the script. Provide the video, visible reference sheets, shot plan, and production manifest.

### Typical layout

```text
zeroanime-projects/<story-slug>/
  brief.md
  production.json
  assets/
    style-lock.md
    style-frame.png
    contact-sheet.png
    characters/
    props/
    environments/
  editorial/
    shot-plan.md
    storyboard.png
  references/
    motion-notes.md
  renders/
    film.mp4
```

Save portable SVG or PNG sheets and source artwork when using a CPU render. Place a drawing and its ID label together. A camera-facing drawing is a viewport into the same asset. Keep the underlying silhouette, proportions, clothing sides, surface seams, and scale links legible at the intended output size. Finger contact detail belongs in both the prop and hand sheets. Environment views share one floor layout, light vector or participating light positions, and coordinate landmarks.

### Style lock

Start with the [shared style preset](../assets/style-preset.json). Its color roles and rendering defaults are the same across projects. Record its ID and the following choices on the style page, then match them in the actual palette and sheets.

| Key | What to record | Evidence in the frame |
| --- | --- | --- |
| Palette and depth | Dark foreground, near and far tonal groups, scene key and bounce hues, licensed fonts if used | Cool midtone structure, limited warm peaks, readable character |
| Surface language | Facet count by scale, outer edge treatment, fine marks by material, texture scale and attachment | Rock, glass, wood, cloth and skin keep distinct texture and light responses |
| Light and contact | Key, bounce and fill direction, receiving plane, shadow direction, high-value area, reflection masks | Highlight, silhouette, shadow and reflection respond to the same physical scene |
| Character identity | One skeleton map, proportions, hair, expression limits, wardrobe, joint and anchor conventions | Same person at wide, medium and close distances, with consistent marks and colors under view and light changes |
| Space and props | Layout, floor, counter and wall planes, paths, hit or grip points, prop dimensions and orientation | Stable geography across cuts and plausible object placement and handling |
| Motion and rendering | Timebase, exposure conventions, movement scale by driver, depth and camera rules, output codec, measured delivery size | Controlled cadence, solid contacts, no missed frames, and painterly texture that stays attached |

Reasonable defaults in the skill support a one-sentence request. Delivery dimensions, captions, explicitly requested style details, or licensed identity assets supplied by the user take precedence. Keep original project identities separate from unrelated productions. When carrying a character into a sequel, start from the same source files and approved views.

## Example — the one-sentence pub scene

**Input:** “Create a 10 sec video of a man sitting in a bar and drinking beer.”

An original adult patron sits at a corner of a varnished wood bar. An amber source above and to the right catches the glass and collar. Shadowed foreground shelves and an uneven beam create a dark enclosure with a clear visual opening. Through his sip, the quiet room and his stance remain recognizable. Plan no dialogue by default. Use room tone, subtle cloth, a glass lift, a swallow if it reads, and the glass touching down.

**Build first.** Make a patron turnaround with front, left three-quarter, profile, and rear views, a resting and sipping expression, neutral and bent arm shapes, right-hand glass grips, seated posture, and the drinking motion extremes. Make a glass sheet showing its width, rim shape, contact points, liquid at rest and through tilt, foam, transmissive edges, and highlight treatment. Make the stool, bar, shelving, fixtures, bottles and background glassware sheets as individual or grouped assets. Make an environment sheet with seating position, counter height, room lighting, entrance, and the view axis. Choose the same glass and right hand for every shot.

At 24 fps the output is exactly **240 frames**.

| Shot and inclusive frames | Camera and action | Continuity and reference checks |
| --- | --- | --- |
| S010 — F000–047 | Locked wide from the open end of the bar. Establish the seated adult, glass, and room. A quiet breath or glance reveals intent. | Verify pelvis support and breath. Keep counter, stool, light, glass footprint, and axis identifiable in this frame. |
| S020 — F048–095 | Medium three-quarter from the same side of the axis. Reach begins near F056, grip settles near F078, lift begins near F088. | Compare seated reach and torso with an independent body source. Use close footage for the finger sequence. The right hand stays on the same glass points after grip. |
| S030 — F096–159 | Tighter side angle on hand, rim and face, still on the established side. Bring the rim to the lips around F112, hold the sip through F137, separate near F145 and begin the descent. | Match cup height, hand orientation and screen direction across the cut. Check lip and rim contact, hand weight, tilt, liquid surface, highlight and jaw or throat motion from footage and the checked drivers. |
| S040 — F160–239 | Return to a medium on the established side. Lower the same glass. Place it on its registered spot around F192, then release and settle for the final hold. | Match lowering phase at the cut. Review the liquid and sleeve lag, foot and seat support, exact glass contact, shadow, surface reflection, and sound cue. |

Use this example to understand the deliverable and the continuity logic on one sentence. It is a starting shot plan. The source IDs and actual comparison decisions come from the selected references during production.

## Production manifest

Save `production.json` in the project root. Keep paths relative to that root so the project can travel. Use lowercase asset or track IDs that are readable and stable. `style` identifies the style lock file. Each character, prop group, environment and animated effect used across shots gets a stable `assets` entry with a presentation sheet and at least one locked source file. An asset may list additional views, masks, or grouped source art. Each file record stores the real SHA-256 for the version selected.

A shot begins where the prior shot ends plus one. Each track's checks cover the shot's complete range using inclusive frame numbers. For an actor who enters later, use a hidden interval before entry. Use `body` for broad human motion that needs independent comparison, and `detail`, `effect`, `camera`, or `graphic` for the other tracks. An applicable body track records the 3D Valley search, including the actual query and outcome, and identifies two independent sources. Use `provenance` to identify the original underlying take. Two sites distributing the same take share this value.

The example below is an excerpt showing the shape of the records. Replace its illustrative file hashes, sample IDs, and observation notes with actual values. Continue each array through the full shot.

```json
{
  "format": {
    "width": 960,
    "height": 1280,
    "fps": 24,
    "frames": 240,
    "video_codec": "h264",
    "audio": "required"
  },
  "style": {"path": "assets/style-lock.md", "sha256": "<actual 64-hex checksum>"},
  "assets": {
    "patron": {
      "kind": "character",
      "sheet": {"path": "assets/characters/patron-sheet.svg", "sha256": "<actual checksum>"},
      "sources": [{"path": "assets/characters/patron-source.svg", "sha256": "<actual checksum>"}]
    }
  },
  "references": {
    "body_library": {
      "provider": "3d-valley",
      "method": "mcp",
      "provenance": "<original take identifier>",
      "locator": "<clip ID or source URL>",
      "segment": "<source time or frame range>",
      "observation": "<movement visibly reviewed>"
    }
  },
  "shots": [
    {
      "id": "S010",
      "start": 0,
      "end": 47,
      "camera": "Locked wide from the open end of the counter",
      "assets": ["patron"],
      "tracks": [
        {
          "id": "body.seat",
          "kind": "body",
          "catalog_search": "3D Valley query, result and inspected segment or closest-match gap",
          "checks": [
            {"start": 0, "end": 47, "state": "held", "note": "Pelvis is fixed on the seat through the opening hold"}
          ]
        }
      ]
    }
  ],
  "movie": "renders/film.mp4"
}
```

| Check state | Required evidence or relationship |
| --- | --- |
| `verified` | Use `refs` with the actual reference IDs and a `note` recording what matched or what was corrected and rechecked. At least one source came through MCP. For a broad body movement, use two independent references, with the independent comparison also retrieved through MCP and the 3D Valley search recorded. |
| `derived` | Use `drivers` with the IDs of checked tracks in the same shot, plus the surface, attachment, or projection review in `note`. Add any footage as `refs`, for example water glint breakup checked against a filmed wet surface. |
| `held` | Record the fixed position or pose and how it was checked in `note`. |
| `hidden` | Record the occluder or reason the property has no visible effect in this range in `note`. |
| `review` | Record the missing source or pending visual check in `note`. The file can be reviewed using `--review`. Final verification requires resolving the interval. |

A file checksum can be computed with `sha256sum` or Python's `hashlib.sha256`. Before animating, pass the project manifest to the bundled verifier with `--assets-only`. The style file, all current source sheets, and their art need to be present. After rendering, run the verifier in regular mode, or in `--review` mode for an interim cut with pending checks.

From the skill directory, use:

```sh
python3 scripts/verify_production.py /absolute/path/to/production.json --assets-only
python3 scripts/verify_production.py /absolute/path/to/production.json
```

Use an integer frame rate or an exact fraction string such as `"24000/1001"`. Audio policy can be `required`, `silent`, or `optional`. The default video codec is H.264. The script compares declared asset usage and hashes, validates contiguous ranges and motion evidence records, and inspects the exported file with FFprobe. The animation's visual quality, original source observations, and whether the case-specific pose reads at speed require the handbook's actual review passes.
