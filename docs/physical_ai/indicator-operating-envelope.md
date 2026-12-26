# Indicator design under operating limits

The [operating-envelope study](../../projects/manipulator/embodiment_indicator_operating_envelope.py) evaluates the two commissioned indicator designs at 48 and 64 ticks. It joins exact archived executions to the requested design, release, policy, payload and schedule. A design must satisfy every requested scenario. Selection minimizes mass, then schedule length.

The standard limits select the 3.60 mm arm at 64 ticks (1.168973 kg). Adding a 91.7 kPa stress cap and a 1.75 s deadline selects the 3.66 mm arm at 48 ticks (1.173944 kg). The lighter 48-tick option has no matching execution, so the latter is the best observed choice, not a proven global optimum.

Under opposing stress and torque reserves, the executed lighter schedule exceeds the stress cap and the executed heavier schedule exceeds the torque cap. The two unexecuted schedules remain unknown. No verified design is selected.

The [decision archive](embodiment-indicator-operating-envelope-v1.json) preserves scenario margins, missing evidence and trace identities. Limits are illustrative. These are synthetic archived simulations, with no new physical measurements or policy training.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_operating_envelope
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_operating_envelope.py
```
