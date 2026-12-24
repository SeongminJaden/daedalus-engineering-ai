# Calibrating one forearm length from synthetic TCP positions

The estimator takes a nominal assembly and a list of known joint positions with observed TCP positions in base-frame metres. Each forearm-length increment translates the wrist joint along the forearm's local x axis. If the world-frame direction at pose i is uᵢ, the positional residual between the observed and nominal TCP is uᵢ ΔL. The estimator subtracts the means of the residuals and directions across the fitting poses, then solves for the single scalar ΔL by least squares. Centering cancels a constant measurement translation without fitting a frame offset. A fixed base-frame orientation and known joint angles are assumed.

Three predeclared fitting poses and one separate check pose are encoded in the evaluator. The single singular value is the norm of the stacked centered directions. Repeated directions (including wrist-only motion) are uninformative for this differential estimator and cause refusal. With known absolute positions and a perfectly known frame, a different uncentered estimator could use even one pose. Malformed or out-of-travel observations and estimates implying a nonpositive final length are rejected.

The synthetic observation generator uses each offset plant to produce noiseless FK positions. The estimator receives neither the true offset nor the held-out observation. After fitting once per plant, the held-out posture measures absolute TCP residual; the task start, task goals and their tracking errors never enter the fit. Each estimated assembly supplies IK and inverse dynamics for the original two commands. The actual plant supplies initial FK, joint feedback, motion, achieved goal error and beam loads. The [factorial controls](short-length-factorial.md) preserve the matched-geometry and nominal-geometry outcomes, the unchanged frozen commands, corrected joint seed, 625 ms schedule, 32 Hz control, 256 Hz plant and ±4 N·m clamp.

This verifies the isolated parameter with exact model-generated positions. Encoder and sensor noise, fixture or tool rotation, unknown joint zeros, structural deformation, absolute metrology calibration and performance on measured hardware remain unassessed.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_length_estimation /tmp/daedalus-short-length-factorial.json > /tmp/daedalus-short-length-estimation.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_length_estimation.py
```

## Results

| Offset (mm) | Goal | Nominal error (mm) | Estimated error (mm) | Matched error (mm) | Estimated-case peak stress (kPa) | Peak tip displacement (µm) |
|---:|---:|---:|---:|---:|---:|---:|
| -0.5 | 1 | 1.877512 | 0.705219 | 0.705219 | 74.769 | 0.2297 |
| -0.5 | 2 | 1.710580 | 0.491447 | 0.491447 | 74.551 | 0.2297 |
| +0.5 | 1 | 0.989472 | 0.725085 | 0.725085 | 75.169 | 0.2339 |
| +0.5 | 2 | 1.005575 | 0.510681 | 0.510681 | 74.951 | 0.2339 |

The three-pose centered design had rank one and singular value 0.504270. The held-out TCP residual was at most 1.14e-16 m. All four estimated-geometry runs passed with no clipping or stops; the nominal model passed one of four. Across the four cases, deadline error differed from matched-geometry controls by at most 1.34e-13 m. The fitted corrections were −0.500000 and +0.500000 mm to six decimal places.

Report SHA-256 `9932df6e4b7c2bf6e54f8f19b531edb06e90fd2904ad0a8e44437d3aab0e15eb`.
