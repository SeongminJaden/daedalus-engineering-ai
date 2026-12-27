# Selecting a spring rate for the grating reference

The [rate study](embodiment-grating-spring-rate-choice-v1.json) intersects
signed torque inequalities across 130 prescribed motion samples and four
stationary holds. The fixed lug, anchor and free pin length give a modeled
rate interval of 238.344 to 27,412.185 N/m. The lower bound is set by the
second donor at tick 53. The upper bound is set by the first donor at tick 64.
The upper bound is a torque constraint and does not establish spring strength.

With wire and mean coil diameters unchanged, 24 active turns give 246.875 N/m.
This is the largest integer turn count at or below the original 30 that meets
the lower bound. The ideal peak torque is 3.697703 N·m, leaving 0.002297 N·m
against the 3.70 N·m cap. The estimated active wire mass is 1.005 g, leaving
10.841 g for hooks and mounts under the prior mass metric.

The prior conservative added-mass gravity allowance would reduce the margin
to -0.003511 N·m. The selected geometry requires revised ends to retain the
same free pin length. Installed fit, mass distribution, strength, fatigue,
mount loads and closed-loop tracking remain unverified. Structural and
stock checks are inherited from the unchanged prescribed arm reference.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_spring_rate_choice
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_spring_rate_choice.py
```
