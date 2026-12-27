# Complete discrete lower-wall coverage

The [yaw relay study](../../projects/manipulator/embodiment_lower_wall_yaw_relay.py)
starts from the 3.59 mm plant's independently commissioned yaw-reset hold.
It executes the registered relay target for 64 ticks at 150 g. The
indicator endpoint is not used as the release.

The task passes at 3.584546 N·m peak requested torque, 89.603548 kPa
peak stress and 0.293313 mm terminal error. No command clips. The minimum
sampled gap is 45.793 mm.

The [coverage update](embodiment-wall-coverage-all-v3.json) now contains
8/8 nominal and −10 µm cells for the 3.60 mm design. Under 92 kPa and
3.70 N·m caps it is eligible and selected. The 3.66 mm design has no
lower-wall samples. At 91.7 kPa the 3.60 mm indicator samples fail.
The +10 µm cells, continuous tolerance interval, full-batch duty and
hardware remain unverified.

[Execution report](embodiment-lower-wall-yaw-relay-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_lower_wall_yaw_relay`.
For the archived decision use
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_wall_coverage_update --all`.

[Upper-wall indicator](upper-wall-indicator.md) adds the ninth discrete case; three upper cases remain unobserved.
