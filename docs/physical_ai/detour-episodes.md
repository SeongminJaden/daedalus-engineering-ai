# Paired embodiment episodes from the loaded detour

The [JSONL](embodiment-detour-episodes-v1.jsonl) contains four achieved episodes. Each line carries the initial six joint angles and velocities, both Cartesian goals, design, policy, joint-reference and command digests, payload, controller/plant clocks, limits, phase outcomes and source pointers. The [manifest](embodiment-detour-episodes-v1-manifest.json) pins the byte hashes of the seven input files and the export. Each phase has a digest of its entire source stage and its achieved trace; the full joint and CAD samples remain in the referenced archive.

| Design | TCP payload | First-leg deadline | First-leg clipped updates | First-leg overlaps | Route verdict |
|---|---:|---:|---:|---:|---|
| Nominal, 4.5 mm wall | 0 g | 3.125 s | 0 | 0 | Pass |
| Nominal, 4.5 mm wall | 125 g | 3.125 s | 11 | 0 | Fail |
| Nominal, 4.5 mm wall | 125 g | 3.750 s | 14 | 1 | Fail |
| Short, 4.5 mm wall | 125 g | 3.750 s | 9 | 3 | Fail |

The trained short-arm ridge clone supplied two frozen Cartesian commands on synthetic training/evaluation data. The intervening joint detour is planner-authored; the nominal design uses retargeted joint references. The achieved states come from simulated feedback. The exporter performs no policy inference, training, plant replay or geometry calculation.

All four episodes belong to one reused synthetic evaluation group with the same ordered goals and starting state. Keep the entire task/seed group intact when combining datasets.

The first two rows form the matched payload comparison. The manifest identifies both source hashes, their common pair ID and the digest of all three phases’ time-stamped joint references. Pair validation requires identical design, policy, saved commands, joint references, limits, clocks, goals and initial joint positions and velocities. At the same 3.125 s first deadline, adding a known 125 g TCP point mass changed the whole-route verdict from pass to fail. First-leg clipping rose from zero to 11 updates, peak root stress from 94.566 to 129.519 kPa and tip displacement from 0.3811 to 0.5531 µm. These are matched synthetic outcomes under payload-aware feedback.

The manifest names the changed factors for every other pairing. Comparing the zero-load row with either 1.5× row mixes payload and timing. The two loaded nominal rows isolate the first-leg timing change; the two 1.5× loaded rows share timing but differ in both design and joint reference. None provides an independent task or hardware evaluation.

Regenerate both files into a destination directory and validate the checked-in package:

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_episodes /tmp/detour-episodes
.venv/bin/python -m projects.manipulator.embodiment_detour_episodes docs/physical_ai --verify
.venv/bin/python -m pytest -q tests/test_embodiment_detour_episodes.py
```
