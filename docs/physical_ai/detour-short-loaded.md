# Short forearm on the loaded detour

The [short candidate](embodiment-detour-short-loaded-v1.json) has a 145.461538 mm forearm, 20 mm shorter than the [nominal loaded control](embodiment-detour-loaded-retime-v1.json). Both have 4.5 mm inward walls, 50 × 70 mm forearm outer sections and 90 × 150 mm bases. Each model supplies its own link inertia, beam properties and stock solids. The known 125 g point mass at the TCP enters controller, plant and beam.

The generator checks the original short-arm policy donor before the base resize, then the tall-base short-arm plant at its original 4 mm wall against the saved design hashes. It verifies the original short policy commands and joint references from the earlier detour and release records. Both command endpoints pass a direct FK check on the thickened short arm. The two intermediate joint waypoints came from the planner. The nominal control uses its own archived retargeted joint knots. Both branches share the absolute task goals, initial joint state, segment clocks, limits and policy identity. This compares the two design-specific references together with their corresponding arms.

The first leg takes 24, 36 and 60 updates at 32 Hz. Eight hold updates place release at 4.000 s, then 20 updates place the final checkpoint at 4.625 s if released. Each applied torque is held for eight 256 Hz midpoint substeps, with a ±4 N·m cap. Forearm stress and displacement use actual loaded acceleration and the applied torque on each available side of the control sample. The ten nonadjacent stock pairs are checked at achieved controller states. The 1 mm, 100 kPa and 0.5 µm criteria are illustrative; this simulation does not establish swept clearance, payload-body clearance, material or actuator qualification.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_short_loaded > /tmp/detour-short-loaded.json
cmp /tmp/detour-short-loaded.json docs/physical_ai/embodiment-detour-short-loaded-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_short_loaded.py
```

| First-leg result | Nominal | Short |
|---|---:|---:|
| Deadline error (mm) | 0.545 | 0.549 |
| Peak requested torque (N·m) | 5.152 | 4.358 |
| Clipped commands | 14 | 9 |
| Peak stress (kPa) | 122.019 | 108.709 |
| Peak displacement (µm) | 0.5181 | 0.3639 |
| Controller ticks with stock overlap | 1 | 3 |

The short arm passed every hold-release check at 0.247 mm error and reached the final goal at 0.122 mm. Its second-leg peak stress was 93.491 kPa, below the illustrative limit. The first leg still failed clipping, stress and sampled clearance; stock overlapped at ticks 25–27. Neither design passed the whole-route screen.
