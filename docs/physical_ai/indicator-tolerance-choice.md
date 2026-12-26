# Design choice with explicit sampled-wall coverage

The [decision consumer](../../projects/manipulator/embodiment_indicator_tolerance_choice.py)
reads pinned commissioning and task archives. It checks trace hashes and
state handoffs, then selects the lowest nominal modeled mass among designs
that satisfy the caller's task deadline, physical caps and required wall
samples. Missing evidence remains unknown. The task deadline excludes
commissioning, which is also recorded in the evidence.

| Deadline | Required samples | Selection |
| --- | --- | --- |
| 1.50 s | Nominal | 3.66 mm |
| 2.00 s | Nominal | 3.60 mm |
| 2.00 s | Nominal and −10 µm | 3.60 mm |
| 2.00 s | Nominal and ±10 µm | None |

The 3.59 mm trace is the lower sample of the 3.60 mm design. The 3.66 mm
design has no lower-wall observation, and neither design has an upper-wall
observation. At a 91.95 kPa cap the lower 3.59 mm sample is ineligible.
These discrete simulations cannot establish interval robustness.

The [example decision](embodiment-indicator-tolerance-choice-v1.json)
uses the default physical caps and requires nominal and lower samples.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_indicator_tolerance_choice --deadline-s 2 --coverage nominal_lower
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_indicator_tolerance_choice --deadline-s 2 --coverage nominal_both
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_indicator_tolerance_choice.py
```
