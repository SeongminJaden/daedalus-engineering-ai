# Joint spring and schedule selection

The [joint selector](../../projects/manipulator/embodiment_grating_turn_clock_choice.py)
compares the 23- and 24-turn designs at 95% of each nominal rate. Both use the
same donor releases, task, controller protocol and registered limits. It chooses
the fastest observed schedule that passes all modeled gates on both starts and
fits the caller's deadline. Equal-duration ties favor fewer active turns.

| Turns | Duration | Evidence | Worst requested torque |
| ---: | ---: | --- | ---: |
| 23 | 2.0 s | Failed torque gate | 3.700122 N·m |
| 24 | 2.0 s | Failed torque gate | 3.702875 N·m |
| 23 | 2.5 s | Passed modeled gates | 3.680507 N·m |
| 24 | 2.5 s | Unassessed | Unknown |

The [decision record](embodiment-grating-turn-clock-choice-v1.json) abstains
at 2 s and selects the 23-turn, 2.5 s combination when that deadline is allowed.
The untested 24-turn schedule remains unknown. These are ideal-plant simulations
and do not qualify installed hardware or other rate variations.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_turn_clock_choice --deadline 2 --deadline 2.5
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_turn_clock_choice.py
```
