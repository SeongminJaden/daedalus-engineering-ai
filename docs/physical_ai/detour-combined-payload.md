# Adding a 125 g TCP point mass to the combined nominal detour

The [zero-load replay](embodiment-detour-nominal-combined-v1.json) supplies the starting state, reference and policy identities, and phase clocks. The [loaded replay](embodiment-detour-combined-payload-v1.json) evaluates one additional payload on this reused synthetic route. The 4.5 mm nominal forearm and 90 × 150 mm base use their registered stock inertias. The controller and plant both know the 0.125 kg point mass at the TCP origin. Its Jacobian contributes translational inertia, gravity and velocity bias; the point has zero intrinsic rotational inertia.

Every 32 Hz update recomputes requested torque from achieved joint state and the original reference, with gains 36 and 12 and a ±4 N·m clamp. Eight explicit-midpoint substeps integrate each held command at 256 Hz. Position and velocity carry across phases. The first checkpoint is 3.125 s. An eight-period hold checks the 1 mm goal, applied-command clipping, stock clearance, 100 kPa root stress and 0.5 µm tip displacement for release at 3.375 s. A refused release leaves the second goal at 4.000 s unassessed. The first-leg diagnostic runs into the hold when the plant completes that leg.

At controller boundaries the beam uses achieved state, acceleration from the loaded plant, and the effective wrench of the same TCP payload and downstream links. Every available incoming and outgoing torque is checked against its projected elbow moment. The ten nonadjacent stock pairs are checked at achieved controller samples. The point payload has no collision shape. The beam is linear and equivalent-static, the plant is rigid, and the caps are illustrative. This single load case supplies neither a payload capacity nor continuous clearance or physical validation.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_combined_payload > /tmp/combined-payload.json
cmp /tmp/combined-payload.json docs/physical_ai/embodiment-detour-combined-payload-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_combined_payload.py
```

| Payload | First checkpoint error (mm) | First peak requested torque (N·m) | First clipped updates | First peak stress (kPa) | First peak tip displacement (µm) | Whole route |
|---|---:|---:|---:|---:|---:|---|
| 0 g | 0.912 | 3.797 | 0 | 94.566 | 0.3811 | Pass |
| 125 g | 0.787 | 5.554 | 11 | 129.519 | 0.5531 | Fail |

With the payload the hold passed every release check at 0.369 mm error and the second goal was reached at 0.148 mm error. The second leg exceeded the illustrative stress limit at 101.693 kPa. No travel stop occurred, and every sampled nonadjacent stock pair had positive separation.
