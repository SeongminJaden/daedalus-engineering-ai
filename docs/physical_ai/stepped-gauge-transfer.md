# Stepped gauge-block admission

The [study](../../projects/manipulator/embodiment_stepped_gauge_transfer.py)
registers five tread centers in the arm-base frame, with 6 mm horizontal
increments and 7 mm vertical drops. The first jointly eligible tread would be
selected before querying either policy. The screen retains the prior fixture
and model-training exclusions and permits no retries.

| Tread | Nearest historical goal (mm) |
| --- | ---: |
| 1 | 14.071 |
| 2 | 10.050 |
| 3 | 13.191 |
| 4 | 16.031 |
| 5 | 12.845 |

All five treads fall inside the 20 mm historical exclusion distance. Neither
policy was queried. No IK or dynamic simulation ran, and all four
design-policy outcomes remain unassessed. This exploratory fixture does not
measure the combined fallback's physical benefit.

The [execution report](embodiment-stepped-gauge-transfer-v1.json) preserves
the complete registration, source identities and exclusions. A focused test
also checks that excluded targets cannot reach either policy. Future fixture
design should establish geometric coverage against the exclusion bank before
freezing a new protocol. Keep evaluation outcomes out of target selection.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_stepped_gauge_transfer`.
