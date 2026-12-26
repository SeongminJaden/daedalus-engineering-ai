# Fixed timing screen for the lighter loaded arm

The [timing screen](../../projects/manipulator/embodiment_indicator_light_retiming.py)
uses the lighter comparator's independently achieved 150 g release, frozen
policy and IK endpoint. It evaluates the registered 32, 48 and 64 tick
schedules at 32 Hz. The 48-tick forecast must match the pinned comparator.

| Duration | Forecast peak stress | Excess above 92 kPa |
| --- | ---: | ---: |
| 1.00 s | 96.097 kPa | 4.097 kPa |
| 1.50 s | 93.455 kPa | 1.455 kPa |
| 2.00 s | 92.540 kPa | 0.540 kPa |

All three schedules satisfy the torque and displacement screens. None
satisfies the stress screen, so no task replay is performed and achieved
performance remains unknown. The heavier selected arm's previously
completed 1.50 s task is retained as a separate control.

The [archive](embodiment-indicator-light-retiming-v1.json) records the full
forecast roster and release lineage. This retrospective timing comparison
uses one synthetic fixture. It establishes no hardware outcome or optimal
duration outside the registered roster.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_indicator_light_retiming
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_indicator_light_retiming.py
```
