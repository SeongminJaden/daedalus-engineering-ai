# Can joint-linear preparation connect the two nominal-arm postures?

Start with the independent 125 g nominal detour trace and its gravity-only archive. Select its earliest recorded joint posture passing travel limits, the shelf’s 4 N·m holding cap, 100 kPa stress limit, 0.5 µm displacement limit and positive gaps for ten nonadjacent stock pairs. Keep each earlier rejection. Tick 107 is the first qualifying posture. It came from a moving trace and has nonzero recorded joint velocity. This study uses its position as a geometric endpoint; reaching it at rest has not been established.

The other endpoint is the wrist-pitch-minus solution selected in the static shelf-start roster. Both endpoints share the exact 4.5 mm wall, nominal arm, 150 mm base section height and TCP payload. At fractions 0/32 through 32/32, interpolate six joint angles linearly. At each pose, assume zero velocity and acceleration for gravity and beam calculations and place the ten nonadjacent stock pairs in OpenCascade. Verify the full stock and static load records at both endpoints against the respective archives. No time law or contact response is assigned.

Both endpoints pass, with minimum gaps of 5.577 and 33.703 mm. The base column and forearm overlap at 11 of 33 samples, from 8/32 through 18/32. The largest sampled common volume is 1,646.320 mm³ at 15/32. Across the grid, peak holding torque is 3.976 N·m, peak stress is 99.761 kPa and peak displacement is 0.407 µm. The overlap rejects this straight connection for the modeled solids. Other paths, swept clearance and dynamic preparation remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_preparation > /tmp/shelf-preparation.json
cmp /tmp/shelf-preparation.json docs/physical_ai/embodiment-shelf-clone-preparation-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_preparation.py
```
