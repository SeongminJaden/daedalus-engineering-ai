# Accelerated indicator motion on the intermediate wall

The [trial](../../projects/manipulator/embodiment_indicator_midwall_fast_trial.py)
screens the previously unexecuted 3.60 mm, 48-tick option using its own
verified 150 g commissioning release, frozen policy action and IK endpoint.
The existing 64-tick execution supplies the matching control.

At tick 39 of 48 (1.21875 s), the reference-path forecast reaches
92,717.329 Pa against a 92,000 Pa cap. The governor withholds execution.
The torque forecast is 3.564792 Nm against 3.70 Nm and displacement is
0.243788 µm against 0.5 µm. The actual accelerated tracking and stress
remain unknown. The 3.66 mm, 48-tick option remains the observed choice
under the separate 91.7 kPa and 1.75 s scenario.

The [archive](embodiment-indicator-midwall-fast-trial-v1.json) retains the
protocol digest, forecast samples, rejection and control identity. This is a
synthetic forecast on reused evidence. It supplies no physical measurement.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_midwall_fast_trial
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_midwall_fast_trial.py
```
