# Flange-circle policy transfer

The [paired study](../../projects/manipulator/embodiment_flange_circle_transfer.py)
registers twelve 30° inspection datums on a 42 mm radius flange circle in
the arm-base YZ plane. It adds the rejected bobbin marks to the historical
exclusion bank. The first jointly geometry-eligible datum is selected before
either policy query, with no retry.

Five datums passed the geometric screen. The first was at 30° and
(430, 194.373, 100) mm. It was 26.835 mm from the nearest historical goal
and 55.761 mm from the nearest training goal. Both independently achieved
yaw releases received an abstention from the frozen policy. The requested
displacement exceeded its support plane by 13.100 mm on each arm.

No command, IK trajectory or dynamics run followed. The two physical task
outcomes remain unknown. This is a policy support failure, not a measured
failure of either robot design. Other datums were not queried.

[Execution report](embodiment-flange-circle-transfer-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_flange_circle_transfer`.

[Combined lesson adapter](combined-lesson-adapter.md) records 16/24 issued commands, matching the existing shell fallback. No dynamics were evaluated.
