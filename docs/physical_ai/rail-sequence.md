# Sequential rail-mark inspection after drive commissioning

Two world-frame marks at (449,199,22) and (461,188,31) mm must be inspected in that order. Both coordinates and the 0.5 and 1.0 s deadlines, measured from release, were fixed before querying the frozen connector supervisor. The evaluator checks goals and actual request displacements against the pinned training, fixture and connector evidence. Each drive starts once, from its hash-verified 125 g commissioning release.

The first accepted leg hands its achieved joint position, velocity and held reference directly to the second. FK of the incoming achieved pose supplies the next policy observation. IK is seeded from those achieved joints; the next rest-to-rest reference starts at the previous reference endpoint while actual velocity carries across the boundary. A first-leg abstention, failed IK, travel stop, clip, or other failed task/physical gate leaves the second leg unqueried. The existing unit-gain teacher can act only after policy abstention; it cannot retry a failed issued command.

| Drive | Entry error at 0.5 s (mm) | Exit error at 1.0 s (mm) | Peak requested torque (N·m) | Peak stress (kPa) |
|---|---:|---:|---:|---:|
| AK10-9 | 0.64115 | 0.79190 | 3.53211 | 92.994 |
| AK80-64 | 0.63563 | 0.75875 | 3.69909 | 92.982 |

Both simulations completed 2/2 with positive sampled nonadjacent stock gaps, no clipping and all structural gates passed. The teacher commanded entry on each drive. At the achieved entry state the frozen octant policy issued the exit command. The second-leg result is conditional on that supervised first-leg execution. This is a synthetic two-mark task at fixed 32/256 Hz clocks; sampled stock checks do not certify swept clearance or physical rail/tool contact.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_rail_sequence`. Canonical report SHA-256 is `bf60ca9b3dcf40aa71d899d2dbd93fe69288eeec49207703b937a2e446e1e253`.
