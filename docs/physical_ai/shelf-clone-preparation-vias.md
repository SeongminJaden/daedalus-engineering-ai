# Using archived detour phase endpoints as preparation waypoints

Keep the exact nominal-arm start and destination from the failed straight preparation trial. Predeclare all three final achieved postures from the first motion, hold and second motion of the separately archived nominal detour, in that order. No intermediate pose is chosen from its shelf outcome. Each candidate connects start to waypoint and waypoint to destination by linear joint interpolation over 32 intervals per segment. Both segment records include the shared waypoint, leaving 65 sampled positions per candidate.

Verify all five distinct endpoints against their archived six-axis static torque and beam record and ten-pair CAD digest. At every interpolation sample, use the same 125 g TCP load, nominal arm, 4 N·m torque cap, 100 kPa stress limit and 0.5 µm displacement limit. Require joint travel and positive distance for every nonadjacent stock pair. The archive records the sampled demand, all failed constraints and all failed pair witnesses. Its zero-velocity gravity calculations are stationary counterfactuals; the source detour velocities remain recorded. No timing, braking transition, policy action, dynamic tracking or swept clearance is inferred.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_preparation_vias > /tmp/preparation-vias.json
cmp /tmp/preparation-vias.json docs/physical_ai/embodiment-shelf-clone-preparation-vias-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_preparation_vias.py
```

All three archived waypoints and all sampled first segments passed. The second segments intersected the base column and forearm at 12, 12 and 11 positions respectively. The maximum sampled common volumes were 1,650.229, 1,652.324 and 1,616.167 mm³. All load and travel checks passed on all three paths. The highest static stress was 99.949 kPa on the second-motion-end candidate; peak holding torque across the roster was 3.976 N·m. None of the three paths qualified.
