# Continuous execution of the selected dowel schedule

The [selected timing study](frame-timing-transfer.md) chose 24 ticks on matched development starts. This study executes that choice continuously on the reused two-mark dowel route. The short arm, frozen policies, mass cap, plant and controller remain pinned. The second leg queries forward kinematics from the achieved first endpoint and solves IK again. Joint positions, velocities and controller references carry across the boundary.

| Mark | Final position error | Peak requested torque | Peak stress | Minimum gap |
| --- | ---: | ---: | ---: | ---: |
| First | 0.219 mm | 3.4183 N·m | 87.315 kPa | 51.768 mm |
| Second | 0.340 mm | 3.5329 N·m | 86.673 kPa | 51.017 mm |

Both policies pass both marks in 1.50 s with zero clipped commands, under the 3.70 N·m and 92 kPa gates. They issue identical commands, so four decisions share two simulations. The first trace reproduces the archived matched-start trace. The second trace differs from its matched-start control and uses the actual handoff. The result is a simulation on a development route. It establishes neither held-out transfer nor hardware performance. The ceramic target was not rerun.

The [versioned report](embodiment-frame-selected-sequence-v1.json) retains the commands, state traces, gates and source hashes. Reproduce with

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_selected_sequence
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_selected_sequence.py
```
