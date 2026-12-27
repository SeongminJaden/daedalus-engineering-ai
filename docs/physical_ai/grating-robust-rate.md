# Spring selection under rate uncertainty

The [fixed-reference design screen](embodiment-grating-robust-rate-v1.json)
uses the same 130 motion samples and four holds as the prior spring study.
For each signed load, the residual is affine in spring rate. The maximum
absolute residual over a ±5% rate interval therefore occurs at an endpoint.
Intersecting all constraints gives a nominal interval of 250.888–26,106.843 N/m.
The upper bound is mathematical and does not establish a manufacturable spring.

The longest passing active body under the 30-turn ceiling has 23 turns and a
257.609 N/m nominal rate. Its two endpoint demands are 3.698281 and 3.691344 N·m
against 3.70 N·m. The 24-turn weak endpoint requires 3.701027 N·m. The selected
wire mass estimate is 0.963 g, leaving 10.883 g under the prior installation
mass budget. These are reference-load results. The 23-turn design has not been
run in closed loop. Hooks, installed mass and inertia, bracket loads, fatigue,
strength ratings and measured rate variation remain unverified.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_robust_rate
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_robust_rate.py
```
