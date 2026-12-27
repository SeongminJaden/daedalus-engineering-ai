# Upper-wall original-reset indicator

The [study](../../projects/manipulator/embodiment_upper_wall_indicator.py)
independently commissions the 3.61 mm section, then runs the registered
64-tick indicator from its achieved hold at 150 g. The 3.60 mm nominal and
3.59 mm lower samples are matched controls. No hardware measurement is implied.

The upper sample passes with 3.560545 N·m peak requested torque, 91.615118 kPa
peak stress, 0.144161 mm terminal tracking error and zero clipped commands.
The minimum sampled gap is 51.758236 mm. Nominal stress was 91.795124 kPa.
The upper stress margin to 92 kPa is 384.882 Pa.

The [discrete coverage update](embodiment-wall-coverage-upper-v4.json) records
9/12 cases for the nominal design. The upper original relay, yaw indicator and
yaw relay remain unknown. Continuous tolerance, full-batch duty and physical
performance remain unverified. The all-cell selector therefore abstains.

[Execution report](embodiment-upper-wall-indicator-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_upper_wall_indicator`.
Rebuild the coverage with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_upper_wall_coverage`.

[Upper-wall relay](upper-wall-relay.md) adds the tenth discrete case. Both upper yaw cases remain unobserved.
