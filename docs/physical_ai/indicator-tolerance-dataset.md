# Paired design and evaluation records

The [exporter](../../projects/manipulator/embodiment_indicator_tolerance_dataset.py)
turns the pinned indicator studies into a versioned Daedalus-Embodiment
dataset. Each row includes the nominal design, wall offset, task group and
requested schedule. Observed rows also carry the actual design identity,
release and phase trace hashes, policy requests, metrics and archive lineage.
Unobserved samples retain their design inputs with null outcomes.

The [example dataset](embodiment-indicator-tolerance-dataset-v1.json) contains
six requested samples across two nominal designs. Three have simulated
outcomes and three are missing. All belong to one reused synthetic task
evaluation group. No training split or independent generalization result is
created. Changing caller caps changes the decision context while preserving
the same row hashes.

The exported records reproduce the registered selection of 3.60 mm at 2 s
with nominal and lower-wall coverage. A 1.5 s nominal-only decision selects
3.66 mm. Requiring both wall offsets leaves no eligible design. A 91.95 kPa
stress cap also leaves no choice under nominal-plus-lower coverage.

The validator regenerates the dataset from pinned archives and rejects
fabricated outcomes, changed sources, duplicate samples and split changes.
It does not run simulation or train a policy.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_indicator_tolerance_dataset --deadline-s 2 --coverage nominal_lower
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_indicator_tolerance_dataset.py
```
