# Numeric controls for the paired length-calibration dataset

The [v2 supplement](embodiment-length-noise-controls-v2.json) adds the eight unique full-run controls to the [original v1 dataset](embodiment-length-noise-evaluation-v1.json). Each compact control records numeric tracking error, peak absolute applied joint torque, peak root stress and peak tip displacement with its source pointer and run digest. The signed-noise rows continue to come directly from v1. Repeated references to a clean or nominal control across signs are counted once per actual arm and goal.

| Method | Numeric passes | Worst terminal error (mm) | Peak applied torque (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) |
|---|---:|---:|---:|---:|---:|
| Nominal geometry | 1/4 | 1.877512 | 2.972418 | 75.333 | 0.2333 |
| Clean calibration | 4/4 | 0.725085 | 2.977807 | 75.169 | 0.2339 |
| Signed-noise calibration | 8/8 | 0.769208 | 2.978061 | 75.176 | 0.2339 |

Every method must cover both actual lengths and both goals; signed noise must also cover both perturbation signs. The numeric screen compares terminal error to 1 mm, stress to 100 kPa, tip displacement to 0.5 µm and applied torque to the existing 4 N·m simulation clamp. The torque comparison checks the recorded applied command; it supplies no motor rating. Clean and signed-noise calibration meet all four numeric limits. Nominal geometry fails on tracking. Missing metrics or controls prevent a complete pass.

Clean runs are recovered from the [noiseless estimation report](short-length-estimation.md). Its nominal references lead to the complete [nominal calibration runs](short-length-calibration.md). Reconstruction checks both files' exact byte hashes, each nested run digest against v1, the frozen-policy and actual-plant identities, goals, gate commands, requests and the initial joints in the actual traces. It takes the new-start posture from v1 and verifies actual trace starts because the older nominal report inherited a stale protocol seed. Stress and displacement maxima are recomputed from the saved beam samples and checked against their stored peak witnesses; peak absolute applied torque is calculated across every recorded command and joint. None of these operations runs the plant or fits a model.

## Reproduction

The packaged decision needs only the two durable JSON files already in the repository:

```sh
.venv/bin/python -m projects.manipulator.embodiment_length_noise_v2 > /tmp/daedalus-length-noise-choice-v2.json
.venv/bin/python -m pytest -q tests/test_embodiment_length_noise_v2.py
```

To reproduce the supplement from the pinned full reports:

```sh
.venv/bin/python -m projects.manipulator.embodiment_length_noise_v2 --rebuild /tmp/daedalus-short-length-estimation.json /tmp/daedalus-short-length-calibration.json | cmp - docs/physical_ai/embodiment-length-noise-controls-v2.json
```

Supplement SHA-256 `1f8c7b267fe6599550cf9c7c01d60b88b88417c77737be0f3742763060c8e0cf`. Decision SHA-256 `83b3a89c87eec452cae7f37eb00d120055b47f229458ce24c5788a6613e0db07`. The single synthetic evaluation group and its task and calibration splits retain their v1 meaning.
