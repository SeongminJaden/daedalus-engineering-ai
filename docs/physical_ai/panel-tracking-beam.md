# Tracking two authored panel corners under torque saturation

The two goals in the base frame are (500, 135, −20) and (500, 135, +20) mm. They are the first two corners in the original fixed four-corner panel ordering, selected before evaluating the tracking results. The same goals apply to the short, nominal and long arms. This task is an independently authored synthetic development panel. Only two corners on one panel are evaluated.

The input is the [archived 250 ms quintic study](clone-gain-quintic.md). Each move starts independently at rest at that corner's achieved standoff IK seed, with its original design and joint reference. Preparation of the standoff and travel between corners are outside this experiment. Frozen and gain-adapted clones each abstained at both corners on every design. Their twelve unavailable paths remain unassessed. Only the six deterministic teacher references enter the simulation.

The [tracking controller](clone-gain-quintic-tracking.md) uses gains 36 and 12, 32 Hz control, an eight-substep 256 Hz explicit midpoint plant, zero payload and separately applied symmetric 4 and 3 N·m torque caps. The [achieved-state beam evaluator](clone-gain-tracking-beam.md) uses the held applied torque at each interval's beginning and end. Sixteen one-sided samples per run capture the response on either side of a controller switch, including only the preceding torque at the deadline. The metrics are terminal Cartesian goal error, equivalent-static root stress and transverse forearm-tip displacement. A design and method pass the paired scenario only when both corners meet all three inclusive illustrative limits (1 mm, 100 kPa, 0.5 µm). Vibration, between-sample structural peaks, collision clearance and physical actuator or material qualification are unassessed.

## Reproduction

Generate the input using the quintic study above, then run:

```sh
.venv/bin/python -m projects.manipulator.embodiment_panel_tracking_beam /tmp/daedalus-clone-gain-quintic.json > /tmp/daedalus-panel-tracking-beam.json
.venv/bin/python -m pytest -q tests/test_embodiment_panel_tracking_beam.py
```

## Results

| Teacher design | Corner | Cap (N·m) | Goal error (mm) | Clipped updates / 8 | Peak stress (kPa) | Peak displacement (µm) | Scenario |
|---|---:|---:|---:|---:|---:|---:|---|
| short | 0 | 4 | 0.1982 | 0 | 74.290 | 0.2306 | pass |
| short | 0 | 3 | 0.1982 | 0 | 74.290 | 0.2306 | pass |
| short | 1 | 4 | 0.1982 | 0 | 74.290 | 0.2306 | pass |
| short | 1 | 3 | 0.1982 | 0 | 74.290 | 0.2306 | pass |
| nominal | 0 | 4 | 0.2115 | 0 | 82.014 | 0.3216 | pass |
| nominal | 0 | 3 | 0.2115 | 0 | 82.014 | 0.3216 | pass |
| nominal | 1 | 4 | 0.2115 | 0 | 82.014 | 0.3216 | pass |
| nominal | 1 | 3 | 0.2115 | 0 | 82.014 | 0.3216 | pass |
| long | 0 | 4 | 0.2245 | 0 | 90.143 | 0.4348 | pass |
| long | 0 | 3 | 0.2245 | 0 | 90.143 | 0.4348 | pass |
| long | 1 | 4 | 0.2245 | 0 | 90.143 | 0.4348 | pass |
| long | 1 | 3 | 0.2245 | 0 | 90.143 | 0.4348 | pass |

Input SHA-256 `84bfe4fe300e6b821dd59d11043b32e29b18ce05d37b891654401d9c44aacf8a`. Report SHA-256 `305378fe3b65bd2298acfd7076b863da3270dc847ddf6a6d3967dbd546c351c7`.
