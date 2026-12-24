# Carrying achieved state to the second shelf target

The [two-site experiment](embodiment-site-fold-shelf-handoff-v1.json) uses the first two points of the [registered shelf_lift task](embodiment-cartesian-path-transfer-v1.json): (480, 170, −40) and (480, 220, −40) mm. The [first-site result](site-fold-shelf-transfer.md) is hash-pinned and reused. The direct branch failed tracking and clipping at 3 s, so it has no second-site IK, trajectory or structural outcome. Only a passing first-site branch is released. This is a reused synthetic held-out family; no policy is fitted or queried.

The second-site position IK starts at the actual achieved joint position. The plant starts at that position with the actual nonzero terminal velocity. The second leg’s initial reference is the preceding terminal *reference*, preserving the commanded position and zero reference derivatives across the handoff. The via lies 3/8 along the line from that reference to the new IK solution, with the same −1 rad wrist-pitch offset. Two rest-to-rest quintics use 36/60 controller periods. Thus the second deadline is 6 s from initial start. Controller gains, 32/256 Hz clocks, ±4 N·m clamp, 125 g TCP point load, 1 mm target criterion, 100 kPa stress, 0.5 µm displacement and sampled nonadjacent CAD checks remain fixed.

The archived second-leg times are local in the plant trace and absolute in the stock rows. The experiment evaluates only these two sites; adjacent bodies, payload geometry, continuous clearance, structural allowables and hardware performance remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_site_fold_shelf_handoff > /tmp/shelf-handoff.json
cmp /tmp/shelf-handoff.json docs/physical_ai/embodiment-site-fold-shelf-handoff-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_site_fold_shelf_handoff.py
```

The folded trajectory reached the first site within 0.824 mm at 3 s. After state handoff it finished 1.567 mm from the second site at 6 s, missing the 1 mm limit by 0.567 mm. The second leg completed with zero of 96 commands clipped, peak requested torque 3.403 N·m, peak root stress 94.599 kPa and peak tip displacement 0.3114 µm. Minimum sampled nonadjacent gap was 51.150 mm. Its squared applied torque integral was 37.907 N²·m²·s. Thus the single-site pass did not extend to both checkpoints on the unchanged schedule.
