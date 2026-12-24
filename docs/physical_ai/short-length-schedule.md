# A longer execution schedule for the three sampled forearm lengths

The [length-transfer report](short-length-transfer.md) showed that adding 0.5 mm to the short forearm pushed the first goal outside its 1 mm tracking limit at 500 ms. After observing that failure, this study selected one alternative schedule of 625 ms. It asks which of the two tested durations passes both goals at all three sampled lengths. This is an exploratory remedy evaluated on the same cases.

Each trial reuses the original gated command, joint seed, IK endpoint, target and matching arm geometry. There are no new policy queries, fits or IK solves. At matched fractions the joint quintic has identical positions, 0.8 times the 500 ms reference velocity and 0.64 times its acceleration. Twenty 32 Hz control intervals replace sixteen. The matched controller (Kp 36, Kd 12) recomputes each requested torque from the evolving state; each ±4 N·m clamped command is held over eight 256 Hz plant substeps. Actual achieved states and applied torques supply forty one-sided equivalent-static beam evaluations per complete 625 ms run. Travel or numerical stops and absent commands remain ineligible.

Eligibility requires a terminal error ≤1 mm, sampled root stress ≤100 kPa and sampled forearm-tip displacement ≤0.5 µm for each of the six design/goal pairs. These are illustrative scenario limits. The evidence covers two tested durations, three discrete geometries, two goals and a single integration grid. It does not establish a minimum duration, a manufacturing interval guarantee, collision clearance or real actuator and material performance.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_length_schedule /tmp/daedalus-short-length-transfer.json > /tmp/daedalus-short-length-schedule.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_length_schedule.py
```

## Results

| Offset (mm) | Goal | Error at 500 ms (mm) | Error at 625 ms (mm) | Peak stress at 625 ms (kPa) | Peak displacement at 625 ms (µm) | Clipped updates / 20 | 625 ms result |
|---:|---:|---:|---:|---:|---:|---:|---|
| -0.5 | 1 | 0.984503 | 0.705219 | 74.769 | 0.2297 | 0 | pass |
| -0.5 | 2 | 0.691784 | 0.491447 | 74.551 | 0.2297 | 0 | pass |
| +0.0 | 1 | 0.997823 | 0.715147 | 74.968 | 0.2318 | 0 | pass |
| +0.0 | 2 | 0.704841 | 0.501057 | 74.747 | 0.2318 | 0 | pass |
| +0.5 | 1 | 1.011161 | 0.725085 | 75.169 | 0.2339 | 0 | pass |
| +0.5 | 2 | 0.717916 | 0.510681 | 74.951 | 0.2339 | 0 | pass |

Selected duration among the two candidates: 625 ms. Input SHA-256 `18adbc6e9d12328d7a7a7ddcc936626e45f9695ed68673e2fee7639ce3a8a8e0`. Report SHA-256 `75279e83c7bb136b3ccda658683a7bca6123746f024caeb50c61109569a7ef67`.

See the [seed metadata correction](protocol-seed-erratum.md) for the inherited protocol field and authoritative trial start.
