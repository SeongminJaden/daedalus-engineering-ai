# Alternative order on the raised triangular fixture

The predeclared alternative visits marks 1, 3 and 2 on the previously studied fixture. Both arms start from their own achieved keyed-plate releases and retain the fixed 125 g payload, 32/256 Hz controller/plant clocks, 24 ticks per leg, frozen policy and unchanged physical and separation checks. The evaluator verifies each first mark's starting state, target and complete trace against both archived controls before reusing it. Later requests use achieved TCP and carry joint position, velocity and reference. No route or timing search follows the result.

| Wall | Passed / required | Deadline errors in visit order (mm) | Peak requested torque (N·m) | Peak stress (kPa) |
|---|---|---|---:|---:|
| 3.5 mm | 3/3 | 0.5323, 0.4764, 0.4642 | 3.522 | 91.068 |
| 4.0 mm | 3/3 | 0.5317, 0.4765, 0.4686 | 3.624 | 83.026 |

Both routes completed at 2.25 s with zero clipped commands. The original 1–2–3 order planned the same duration but stopped after 0.75 s because the achieved request for mark 2 was within the axial training exclusion; its final mark remained blocked. Reordering changed the two transition displacements enough to clear the protocol checks and satisfy the modeled tracking, stock and beam gates. The comparison contributes four newly executed leg traces; the first mark on each arm is shared. This single alternative uses development evidence from the same fixture. It supplies neither an optimal order nor continuous stock or hardware validation.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_reorder` and verify with `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_reorder.py`.
