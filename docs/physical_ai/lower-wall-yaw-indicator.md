# Lower-wall indicator at the yaw reset

The [study](../../projects/manipulator/embodiment_lower_wall_yaw_indicator.py)
commissions the 3.59 mm plant from the registered +0.04 rad yaw reset
with 150 g, then executes the frozen indicator policy for 64 ticks.
Movement and hold complete before the task starts. Each phase retains its
own state and trace hash.

The task passes with 3.556529 N·m peak requested torque, 91.976201 kPa
peak stress and 0.144189 mm terminal error. No commands clip. The stress
margin against 92 kPa is 23.80 Pa.

The [updated coverage](embodiment-wall-coverage-yaw-v2.json) records 7/8
nominal-plus-lower cells for the 3.60 mm design and 4/8 for 3.66 mm.
The 3.59 mm yaw relay is unmeasured. Upper-wall offsets, continuous
manufacturing tolerance, full-batch duty and hardware remain unverified.
The 7/8 count is coverage, not a pass for the missing cell.

[Execution report](embodiment-lower-wall-yaw-indicator-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_lower_wall_yaw_indicator`.
The coverage update is reproduced with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_wall_coverage_update --with-yaw`.

[Yaw relay](lower-wall-yaw-relay.md) completes the nominal-plus-lower coverage for the 3.60 mm design.
