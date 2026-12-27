# Schedule selection from paired simulation evidence

The [selector](../../projects/manipulator/embodiment_grating_schedule_choice.py)
compares the hash-pinned 64- and 80-tick records for the same 23-turn weak-spring
plant. It checks donor releases, initial commands, goals, limits, spring and
trace hashes before selecting the fastest observed schedule that passes every
modeled gate on both starts and fits the requested deadline.

The [decision record](embodiment-grating-schedule-choice-v1.json) abstains at
2.00 and 2.49 seconds. The 64-tick schedule fails the torque gate, and the
80-tick schedule misses those deadlines. At 2.50 seconds it selects 80 ticks.
Missing donor or gate evidence prevents selection. The result covers only the
two recorded schedules and one ideal weak plant. It does not qualify the
installation or establish performance at other rates or durations.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_schedule_choice --deadline 2 --deadline 2.5
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_schedule_choice.py
```
