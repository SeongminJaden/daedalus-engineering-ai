# Matched timing choices on the ordered spacer route

The 3.9 mm gravity-corrected and 4.0 mm nominal arms each receive the same three schedule choices: 12, 16 or 20 controller ticks per mark at 32 Hz. Both marks use the chosen duration. The 150 g payload, 256 Hz integration, controller gains and torque cap, frozen policy and geometry exclusions remain those of the registered spacer task. The first request and IK endpoint are identical to the design's 16-tick control. The second request is evaluated at the first movement's achieved joint position; velocity and commanded joint reference carry over. Failure or abstention blocks the second mark. The 16-tick records are reused by hash, with no duplicate simulation.

| Ticks per mark | Elapsed from release (s) | Final error, corrected / nominal (mm) | Peak requested torque, corrected / nominal (N·m) | Peak stress, corrected / nominal (kPa) |
|---:|---:|---:|---:|---:|
| 12 | 0.75 | 0.643 / 0.643 | 3.722 / 3.742 | 89.841 / 88.287 |
| 16 | 1.00 | 0.426 / 0.429 | 3.652 / 3.672 | 86.006 / 84.530 |
| 20 | 1.25 | 0.313 / 0.316 | 3.619 / 3.639 | 84.183 / 82.743 |

Both designs completed all three schedules with every registered task gate passing, zero clipped commands, and minimum sampled nonadjacent stock gaps above 49.48 mm. Twelve ticks was the shortest tested passing schedule. It saved 0.25 s relative to the control but increased tracking error and peak loads for both designs. The separate 3.70 N·m reserve scenario from the prior design decision would disqualify both 12-tick options. Both 16-tick controls meet that reserve. Reported elapsed times exclude prior commissioning.

This is a retrospective schedule comparison on one executed spacer pair. The 55 remaining ordered corner pairs have no timing evidence. No controller or policy was trained, and the sampled stock and structural gates are synthetic.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_paired_schedule`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_paired_schedule.py`.
