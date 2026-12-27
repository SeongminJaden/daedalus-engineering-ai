# Upper-wall original-reset relay

The [relay study](../../projects/manipulator/embodiment_upper_wall_relay.py)
reproduces the 3.61 mm plant's commissioning movement and hold. Both trace
hashes and the achieved release match the upper-wall indicator record.
The fixed 64-tick relay uses that release, the registered frozen policy and
150 g payload. The indicator endpoint is not the relay start.

The relay passes at 3.588634 N·m peak requested torque, 89.255554 kPa
peak stress and 0.293311 mm terminal error. No commands clip. Minimum
sampled gap is 45.793071 mm. The torque margin to the tighter 3.59 N·m
limit is 0.001366 N·m.

The [coverage update](embodiment-wall-coverage-upper-relay-v5.json) records
10/12 discrete cases for the 3.60 mm design. Both upper-wall yaw-reset tasks
remain unknown, so the all-cell selector abstains. Continuous tolerance,
full-batch duty and hardware performance remain unverified.

[Execution report](embodiment-upper-wall-relay-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_upper_wall_relay`.
Rebuild the coverage with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_upper_relay_coverage`.

[Upper-wall yaw indicator](upper-wall-yaw-indicator.md) adds the eleventh discrete case. The upper yaw relay remains unobserved.
