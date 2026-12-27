# Upper-wall yaw indicator

The [study](../../projects/manipulator/embodiment_upper_wall_yaw_indicator.py)
commissions the 3.61 mm plant from the registered yaw-offset reset. The
movement and hold use the same reference trajectories as the lower-wall yaw
control. The indicator starts from the achieved upper-wall release.

At 150 g and 64 ticks the frozen policy passes with 3.560545 N·m peak
requested torque, 91.615151 kPa peak stress, 0.144174 mm terminal error and
zero clipped commands. Minimum sampled gap is 51.758224 mm. The stress reserve
to 92 kPa is 384.849 Pa.

The [coverage update](embodiment-wall-coverage-upper-yaw-v6.json) records
11/12 discrete cases for the 3.60 mm design. The upper yaw relay remains
unobserved. The all-cell selector abstains. Continuous tolerance, full-batch
duty and physical performance remain unverified.

[Execution report](embodiment-upper-wall-yaw-indicator-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_upper_wall_yaw_indicator`.
Rebuild the coverage with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_upper_yaw_coverage`.

[Complete discrete wall selection](upper-wall-yaw-relay.md) records all 12 simulated cells and their limiting margins.
