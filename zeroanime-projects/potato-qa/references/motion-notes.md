# Motion notes — potato-qa

## Reference availability (gap)

The skill calls for 3D Valley MCP body references, an independent second MCP source (GitHub CMU BVH or Mixamo), and a footage MCP for hands, cloth and the lob. **None of these MCP servers is configured in this session**, so no external motion clip was retrieved or reviewed. No reference IDs are recorded, and nothing is marked `verified`. This cut is a **review render**. Every moving track is recorded as `review`, with the exact search to run once a reference MCP is connected:

| Track | 3D Valley query to run | Footage or second source to check |
| --- | --- | --- |
| body.upper (lean, breath, head) | `standing idle breathing`, `reach forward pick up object waist height` | Standing reach-and-lift take (CMU "pick up" or Mixamo "Picking Up") |
| body.arm_r (reach, grip, lift, lob) | `pick up small object from table`, `underhand toss` | `hand grabbing potato conveyor`, `underhand lob small object` |
| detail.face (eyes, blink, brow, shake, nod) | — | `seated glance to side close up`, `one blink close up`, `small head shake no`, `small nod` |
| detail.hand_r (finger curl and cradle roll) | — | `fingers turning potato in hand close up` |
| effect.hero (roll in fingers, flight, bounce) | — | `potato dropped into crate`, `potato tossed into bin` |
| effect.belt (belt and potato travel) | — | `potato sorting conveyor belt` (speed, tumble) |
| effect.dust | — | `dust motes in sunbeam` |

## Self-review against the handbook (performed on the rendered frames)

- **Eyes lead the head.** gx shifts at F46–48 and F184–186 before the yaw moves (F50, F188–194).
- **Contacts.** The potato rolls into the open hand at belt speed (no skating). From F100 on, the hero is attached to the hand in every frame until release at F203. It lands at F210 behind the bin's front face and bounces 3 px through F214.
- **Arcs and spacing.** The reach and lift run on Catmull-Rom arcs with slow-in/out. The lob is ease-in (accelerating) to release. The hand overshoots 8 px, then settles.
- **Anticipation and follow-through.** The hand pulls back right F186–190 before the lob, the lean reverses (−0.25 → 1.0), and the hand returns to the rail on 2s.
- **Holds.** The rest pose F000–079 includes a breath cycle of 3.6 s. In the end hold F233–239 the belt and dust keep the frame alive.
- **Exposure.** The character is on 2s, the grab and the lob are on 1s, and mechanical and atmospheric motion is on 1s.
- **Known approximations.** Facial features follow a spherical yaw model, so the body stays frontal while the head turns. The grain is registered to the camera, not to moving layers.
