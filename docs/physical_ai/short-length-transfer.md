# Transferring the short-arm policy across forearm-length deviations

The [factorial study](design-support-factorial.md) found that the short arm passed both new goals at the new start. The [underlying transfer report](design-support-new-start.md) recorded a margin of about 2.2 µm at the first goal. This experiment freezes that policy and independently evaluates forearm length offsets of −0.5 and +0.5 mm without changing the section or material. These two illustrative endpoints do not specify a production tolerance or manufacturing distribution.

The length change moves the wrist origin along the forearm axis by the same amount. FK, forearm mass and inertia, and beam span use the changed assembly. The model and hull retain the nominal training-design identity. At the shared new joint seed the evaluator constructs a fresh request from the changed arm's observed TCP and the unchanged base-frame goal. The transfer is explicit: the gate receives the original model identity while the report separately records the geometry actually used for IK, dynamics and structure. At zero offset, the assembly digest, request and gate decision must match the saved control, and both nominal runs are reused with a second check against the factorial archive.

Issued commands undergo the original position IK and zero-payload static screen. Each completed 500 ms replay uses a 32 Hz feedback controller, a 256 Hz plant and symmetric ±4 N·m cap. Controller inverse dynamics uses the actual geometry in this diagnostic, which assumes exact knowledge of the perturbation. All issued trials start independently at rest. The paired dynamic screen requires both task errors ≤1 mm, sampled root stress ≤100 kPa and tip displacement ≤0.5 µm. It assesses two goals at three discrete geometries. It gives no interval-wide guarantee, finer-grid verification of these specific margins, collision check or hardware qualification.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_length_transfer /tmp/daedalus-design-support-expansion.json /tmp/daedalus-design-support-factorial.json /tmp/daedalus-design-support-new-start.json > /tmp/daedalus-short-length-transfer.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_length_transfer.py
```

## Results

| Length (mm) | Mass (g) | Goal | Deadline error (mm) | Peak stress (kPa) | Tip displacement (µm) | Clipped updates / 16 | Result |
|---:|---:|---:|---:|---:|---:|---:|---|
| 144.962 | 350.691 | 1 | 0.984503 | 75.953 | 0.2297 | 0 | pass |
| 144.962 | 350.691 | 2 | 0.691784 | 74.954 | 0.2297 | 0 | pass |
| 145.462 | 351.901 | 1 | 0.997823 | 76.161 | 0.2318 | 0 | pass |
| 145.462 | 351.901 | 2 | 0.704841 | 75.157 | 0.2318 | 0 | pass |
| 145.962 | 353.110 | 1 | 1.011161 | 76.370 | 0.2339 | 0 | fail |
| 145.962 | 353.110 | 2 | 0.717916 | 75.361 | 0.2339 | 0 | pass |

Report SHA-256 `18adbc6e9d12328d7a7a7ddcc936626e45f9695ed68673e2fee7639ce3a8a8e0`.

Both commands remained inside the frozen policy's gate at every sampled length. All six static endpoints and all six dynamic structural screens passed, with zero clipped updates or stops. The nominal first-goal tracking margin of 2.177 µm became a miss of 11.161 µm at +0.5 mm. That single tracking failure removed the longer candidate from the two-goal eligible set.

See the [seed metadata correction](protocol-seed-erratum.md) for the inherited protocol field and authoritative trial start.
