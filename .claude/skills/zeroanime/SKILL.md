---
name: zeroanime
description: Produce and render an original multi-shot 2D animation from a one-sentence story in the Zeroanime painterly, faceted landscape style. Use for requests that name zeroanime, $zeroanime, or /Zeroanime, or explicitly ask for the handbook's style. Build canonical character, prop, and environment sheets first, then direct cameras, verify natural movement against free references, and deliver the finished video and production assets.
---

# Zeroanime

Turn a sentence into a finished 2D animated vignette. Use the art direction and motion craft in [the bundled handbook](references/motion-animation-handbook.md) and start from the shared [Zeroanime style preset](assets/style-preset.json). Read [the production workflow](references/production-workflow.md) first for deliverables, a manifest example, and a worked 10-second shot plan. Use the relevant handbook chapters as each phase begins.

## 1. Interpret the story

- Treat `$zeroanime` as the skill invocation and `/Zeroanime` as a case-insensitive prompt prefix if it reaches the chat as text. Take the rest as the brief. An example is “create a 10 sec video of a man sitting in a bar and drinking beer.”
- Extract setting, characters, action, duration, and any explicit constraints. Preserve specific facts like who handles which object and what happens. Infer reversible details needed to make the story work, such as time of day, a supporting costume, and a motivated cut. State consequential defaults with the delivery.
- Default to 10 seconds at 24 fps, portrait 3:4 at 960 × 1280, with a short ambience and foley mix where useful. Use the requested duration, orientation, medium, and sound constraints when given. For fractional durations, use the nearest whole frame or the specified timebase and record the exact runtime.
- Write a compact brief with the beginning, change, and end, the focal gesture, and a cast and asset inventory. Roughly identify the camera views and pose extremes needed to build the right art. Continue into production from the sentence. Ask only when a missing input or permission genuinely blocks the requested outcome.

## 2. Make and lock the visual assets

Read handbook chapters 1 and 3–8. Build actual drawings and source assets. Use one project subfolder, such as `zeroanime-projects/<story-slug>/`, or the user's named output directory. Reuse previously locked art when the brief continues an existing project.

- **Style sheet.** Start from the shared preset and record its ID, the chosen color roles, hard, soft, and lost edge examples, depth and natural framing, light direction, repeating material treatments, and one representative still. Use muted green-gray and earth, warm selective key light, strong near silhouettes, broad readable facets, grouped attached grain, localized reflections, and restrained motion. Translate these to the actual setting. An interior bar can use close shelving, roof beams, and doorways as the natural border. Patches of warm light can be motivated by windows and fixtures.
- **Character sheets.** For every visible character, draw the front, three-quarter views needed by the shots, profile, and back, with aligned proportions. Add expressions, hairstyle, costume and material swatches, knee/elbow/shoulder shapes, hands and grips, and the extreme poses needed by the action. Save layered parts, anchor coordinates, occlusion masks, and color/lighting variants with fixed asset IDs. Keep background figures as identified reusable silhouettes or designs if they appear.
- **Object sheets.** Cover every visible story object, set group, and reusable effect in the inventory. Draw important props individually and group incidental objects into labeled set sheets. Show enough views to support shot angles, scale relative to the cast, rigid pivots, grasp points, fill level and motion, wear marks, and light or reflection treatment. Store editable artwork separately from its presentation sheet.
- **Environment sheets.** Make a layout with permanent landmarks, scale, ground/support planes, distances and sightlines, light sources, wet and reflective surfaces, and routes through the space. Paint the needed background and foreground plates or layers. Record which occluders belong in front of a character or prop in each view.
- Save a contact sheet of the locked cast, props, and location. Compare the art in story lighting and at final viewing size. Freeze the chosen asset files by ID and SHA-256 in the production manifest. Reuse those same files and named view variants across shots. When a missing angle forces an asset revision, add it to the same model sheet, version the asset, and recheck all dependent shots.
- Create the locked sheets, source art, and representative still **before** animating shot frames.

## 3. Direct the shots

Read handbook chapters 2, 9, 10, and 12–14. Turn the brief into a timed storyboard and animatic. Use motivated view changes. A short scene can begin wide for geography, move to a medium view for weight and intention, use a close insert for hand or object contact, and return to a held composition to finish. Match the scope to the story. Give the audience time to see each event.

- Set an exact contiguous shot range and record lens or camera type, framing, screen direction, subject and prop coordinates, light, and sound cue for each shot. Keep the action axis and eyeline consistent across cuts. If the camera crosses the axis, show a spatial transition the viewer can read.
- Carry garment sides, hand preference, gaze, footwear, prop orientation, liquid level, light and shadows, and surface contacts through the cuts. Compare the last frame of one shot with the first of the next. Use the same physical anchors and intentional changes when the lens or angle changes.
- Plan keys, breakdowns, spacing, exposures, holds, and lead or lag. Give the face changes of surface and overlap through a turn. Give shoulder, wrist, and cloth individual trajectories while staying connected to their supports. Plan exactly which body, water, reflection, smoke, particle, foliage, light, camera, or title elements change.
- Preview a representative wide, the toughest contact or rotation, and a cut between angles before producing the full frame sequence. Fix the first visible art, spatial, or motion problem and recheck downstream shots.

## 4. Check and correct every movement

Read the [MCP motion checks](references/motion-animation-handbook.md#mcp-motion-checks) and handbook chapters 6, 8–11, 17, and 18.

- Search the free catalog with the 3D Valley MCP for applicable body actions. Confirm the actual clip in a player or from local motion data. Cross-check the body mechanics through an independent free source from GitHub MCP with CMU BVH, Mixamo MCP, or observable live footage. Check availability and use the applicable free catalog controls from the handbook.
- Use a footage MCP for movements such as eye shifts, hands, hair, cloth, liquids, animals, wind, and water. Use observed motion or a proven published animation for effects and graphic moves. Match camera, support, action phase, and material. A search result supplies a candidate. Review the actual motion for evidence.
- Map reference phases to the existing timing and art. Correct contact, arc, weight, yaw, spacing, cloth response, or follow-through locally. Keep intentional style choices and story beats. Check each moving property on each output frame via its reference interval or checked dependency, including single-frame details. Check holds, seams, and stationary points as well.
- Derive each moving reflection, shadow, or light response from the corresponding pose or scene frame and an appropriate surface model. Inspect the actual result against evidence of the material. Record corrections and any gaps in the manifest.
- Discover configured equivalents when a tool is unavailable. Cache reviewed MCP-sourced references and use them locally. If only direct or offline evidence is available, continue making the scene and render a review MP4. Record the exact motion gaps. Use the final designation once the visual review and required reference checks pass.

## 5. Render and deliver

- Render the actual frames and sound. A suitable CPU path is layered SVG or raster artwork, frame-indexed animation with Python/Pillow or a local vector renderer, and FFmpeg with a software encoder. Reuse approved files and motion data throughout. Partition long renders by shot and avoid a GPU-dependent step on the default path. If the user specifies a different output tool, preserve the asset lock and motion checks.
- Export a single MP4 in shot order. Check the actual codec, exact frame count, frame rate, dimensions, and playback. Check the sound mix, any captions, first and last frames, contact points at full speed, and the appearance at small size. Inspect a contact sheet across the cuts, with matching asset views beside it.
- Use [the production validator](scripts/verify_production.py) on `production.json`. Run it with `--review` when reference gaps are recorded, and in strict mode for a final delivery. The tool checks declared files and metadata. Perform the visual and motion reviews separately using the real frame sequence.
- Deliver the MP4, visible art sheets and contact sheet, shot plan, and production manifest containing the motion evidence. Link the files or an organized package. Describe any provisional result and its specific gap clearly. Treat a request to create a video as a request to carry the production through to a rendered result.
