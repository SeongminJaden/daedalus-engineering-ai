# Completing the registered shelf sequence on a fixed third-leg clock

The [three-site replay](embodiment-shelf-third-handoff-v1.json) extends the [retimed second leg](shelf-second-retime.md) to the final registered shelf coordinate, (510, 240, −20) mm. The accepted sequence has absolute deadlines of 3, 7.5 and 10.5 s. The original 3 s second-leg failure remains in the record. The direct branch stays blocked after site one. A missing or failed predecessor prevents a continuation.

Third-site position IK is seeded from the second leg’s achieved endpoint. The rigid plant inherits its position and velocity. The third reference starts at the preceding terminal reference, takes the same 3/8 joint-space via with the −1 rad wrist fold, and ends at the new IK solution. Each reference segment uses a rest-to-rest quintic; the fixed 36/60 control periods give a 3 s third leg. No search, fitting or policy call occurs. This reuses the shelf task family and its previously observed first two sites.

The controller/plant clocks remain 32/256 Hz, with known 125 g TCP mass, gains 36/12 and ±4 N·m torque clamp. Each site requires 1 mm terminal accuracy, zero clipping/stops, forearm stress ≤100 kPa, tip displacement ≤0.5 µm and positive nonadjacent stock gaps at achieved controller samples. The compact artifact stores trace and CAD hashes, source pointers, command and load witnesses and any failed stock pairs. The result concerns simulated checkpoint execution; continuous geometry, physical hardware and material qualification are outside its scope.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_third_handoff > /tmp/shelf-third.json
cmp /tmp/shelf-third.json docs/physical_ai/embodiment-shelf-third-handoff-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_third_handoff.py
```

The folded branch reached site one within 0.824 mm at 3 s and site two within 0.652 mm at 7.5 s. The third-site IK residual was 0.0613 mm. After dynamic replay the third-site error was 1.438 mm at 10.5 s, missing the 1 mm criterion by 0.438 mm. No other third-leg check failed. No commands clipped; peak requested torque was 3.488 N·m, stress 96.772 kPa, tip displacement 0.3199 µm and minimum sampled nonadjacent gap 53.057 mm. The third leg used 39.527 N²·m²·s integrated squared applied torque. The full three-checkpoint screen therefore failed at the final deadline.
