# Empirical demand offsets on a spring-clip tower

The [calibration study](../../projects/manipulator/embodiment_clip_tower_gate_calibration.py)
fits nonnegative per-metric offsets from three dedicated 30 mm positive-axis
jogs at 32 ticks. Each offset is the largest measured minus forecast peak
across those calibration motions, or zero if all residuals are negative.
The frozen offsets are 0.006951 N·m torque, 97.313 Pa stress and 0.276 µm
displacement. The test marks and prior guide-rail outcomes do not fit them.

On the two independent spring-clip tower marks, the original and adjusted
gates made the same decisions. The first command passed in simulation at
0.409 mm error, 86.510 kPa stress and 3.471 N·m requested torque. The second
request remained 4.003 mm outside policy support and was not executed.
All three modes completed 1/2 required marks.

The [report](embodiment-clip-tower-gate-calibration-v1.json) preserves training
traces, fitted offsets, exclusions and test outcomes. Three calibration
motions provide no guaranteed error bound. The experiment does not establish
whether the adjustment resolves the lighter arm's guide-rail false allowance.
No hardware measurements were obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_clip_tower_gate_calibration
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_clip_tower_gate_calibration.py
```
