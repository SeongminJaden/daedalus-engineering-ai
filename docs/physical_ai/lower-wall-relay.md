# Lower-wall relay execution

The [study](../../projects/manipulator/embodiment_lower_wall_relay.py)
executes the fixed original-reset relay on the independently commissioned
3.59 mm wall sample for the 3.60 mm nominal arm. The frozen policy, 150 g
payload and 64-tick deadline match the nominal control. No target is retuned.

The simulated motion requests 3.584546 N·m and reaches 89.6035 kPa peak
stress, with 0.293314 mm terminal error, 45.793 mm minimum sampled gap and
no clipped commands. Relative to nominal, torque falls by 0.002044 N·m
and stress rises by 174.48 Pa. The original indicator remains the tighter
stress case for this sample.

The [coverage update](../../projects/manipulator/embodiment_wall_coverage_update.py)
records 6/8 required nominal-plus-lower cells for 3.60 mm and 4/8 for
3.66 mm. The two lower-wall yaw-reset cells for 3.60 mm remain unknown.
The update preserves witnessed failures under tighter caps. No upper-wall,
continuous tolerance, full-batch or hardware qualification is established.

[Execution report](embodiment-lower-wall-relay-v1.json) ·
[Coverage report](embodiment-wall-coverage-update-v1.json).

`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_lower_wall_relay`
reproduces the simulation. The coverage update reads the archived report.

[Yaw indicator](lower-wall-yaw-indicator.md) adds the seventh lower-wall coverage cell for the 3.60 mm design.

[Yaw relay](lower-wall-yaw-relay.md) completes the nominal-plus-lower coverage for the 3.60 mm design.
