# Paired embodiment episodes from the loaded detour

The [JSONL](embodiment-detour-episodes-v1.jsonl) contains three achieved episodes. Each line carries the initial six joint angles and velocities, both Cartesian goals, design, policy, joint-reference and command digests, payload, controller/plant clocks, limits, phase outcomes and source pointers. The [manifest](embodiment-detour-episodes-v1-manifest.json) pins the byte hashes of the six input files and the export. Each phase has a digest of its entire source stage and its achieved trace; the full joint and CAD samples remain in the referenced archive.

| Design | TCP payload | First-leg deadline | First-leg clipped updates | First-leg overlaps | Route verdict |
|---|---:|---:|---:|---:|---|
| Nominal, 4.5 mm wall | 0 g | 3.125 s | 0 | 0 | Pass |
| Nominal, 4.5 mm wall | 125 g | 3.750 s | 14 | 1 | Fail |
| Short, 4.5 mm wall | 125 g | 3.750 s | 9 | 3 | Fail |

The trained short-arm ridge clone supplied two frozen Cartesian commands on synthetic training/evaluation data. The intervening joint detour is planner-authored; the nominal design uses retargeted joint references. The achieved states come from simulated feedback. The exporter performs no policy inference, training, plant replay or geometry calculation.

All three episodes share one route, ordered goal sequence and starting state. Their single group belongs to the reused synthetic evaluation split; the three rows represent one task/seed group. Keep the group intact when combining datasets. Payload and duration both change between the two nominal rows. Comparing the two loaded rows changes the arm and its reference while holding the Cartesian goals and clocks fixed. These three episodes alone cannot isolate a payload-only effect or establish hardware suitability.

Regenerate both files into a destination directory and validate the checked-in package:

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_episodes /tmp/detour-episodes
.venv/bin/python -m projects.manipulator.embodiment_detour_episodes docs/physical_ai --verify
.venv/bin/python -m pytest -q tests/test_embodiment_detour_episodes.py
```
