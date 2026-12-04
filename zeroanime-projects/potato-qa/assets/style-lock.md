# Style lock — potato-qa

**Preset:** `zeroanime-faceted-v1` (shared palette and rendering defaults, unchanged). **Style frame:** `assets/style-frame.png` (F156, S030).

| Key | Choice | Evidence in frame |
| --- | --- | --- |
| Palette and depth | Near dark: `deep_canopy`, `dark_wood` (ceiling trusses, pillar, sacks, crate). Story mid: `canopy_interior` and `fir_green` wall, `metal` and `belt` conveyor, linen coat and reed apron. Luminous: the window in `far_light` to `beam_edge`. Warm peaks are limited to the window, the shaft, the lamp bulb and the rims. | Cool green-gray midtones; the warm window and the shaft are the only large high values. The inspector reads as the lightest figure on the mid ground. |
| Surface language | Broad facets: wall panels (120 px), 9- to 11-vertex potato outlines with one lit facet, two-tone sleeves and coat with a hard terminator, and a straight terminator across the face. Fine marks are kept for the face, the gloves, the hero potato and the clipboard ticks. | Rock-like potatoes, matte cloth, metal rails with a single highlight line. Glass panes have a sage edge strip and a warm lower glow. |
| Light and contact | The key comes from the screen-left window, upper left, warm. The hanging lamp adds a low glow. The fill is a cool green-gray. Contact shadows fall down-right under every potato. A screen-blended shaft at 0.22 crosses the inspector and the belt. | Lit sides are on the screen-left of the head, coat and sleeves, with a warm rim on the cheek and shoulder. |
| Character identity | One skeleton map (`inspector-source.json`), head 52 px. The hairnet goes over a dark bun. She wears a linen coat, a reed apron with a pencil in the pocket, slate gloves, and holds the clipboard in her left arm. Expression limits are a brow furrow of 1.6 px and a mouth curve of ±1.2 px. | She is the same person in the wide, medium and MCU because one world is rendered through different cameras. |
| Space and props | Layout: far rail y684–698, belt y697–800, lanes y710/742/772, potatoes moving left to right at 4 px/frame, the bin at x298–412 at screen-left, the hero landing at (354,637). | The geography is identical across cuts, and the camera axis is never crossed. |
| Motion and rendering | 24 fps. The character is on 2s, with the grab (F95–105) and the lob (F190–215) on 1s. The belt, motes and flight are on 1s. Rendering is Pillow at 2× supersample with Lanczos down to 960×1280. Each shot has fixed grain (7% large, 6% fine) and a vignette. Output is H.264 yuv420p with AAC 48 kHz. | No boiling: the grain is fixed per camera and identical for S020 and S040. |

**Deviation noted:** The grain is registered to the locked camera, not to each moving layer. The character moves under a static 6–7% grain, which is subtle at 960 px.
