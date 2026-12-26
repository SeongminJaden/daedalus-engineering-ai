# Probe-seat IK seed search

The [bounded search](embodiment-probe-seat-seed-search-v1.json) adds three
registered initial guesses to each of the four [static seat controls](probe-seat-transfer.md).
The alternatives offset wrist pitch by ±0.7 rad or reflect the elbow seed.
All 12 new attempts converge to within 3.60 × 10⁻¹³ rad of the corresponding
original solution. All 16 endpoints pass pose and static torque limits, and
all fail stress and nonadjacent stock checks. No endpoint is selected.

This is a finite seed search at the reused center. It does not prove that
other IK branches are infeasible. Approach, contact and hardware remain
unassessed.

Report SHA-256 `4f39b98c96d4efc1152e2480c13efea64d027a563bbb6da467b8d183b5ed6b6f`.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_probe_seat_seed_search
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_probe_seat_seed_search.py
```
