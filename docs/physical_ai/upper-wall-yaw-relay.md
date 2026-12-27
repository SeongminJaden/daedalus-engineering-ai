# Complete discrete wall selection

The [upper yaw relay](../../projects/manipulator/embodiment_upper_wall_yaw_relay.py)
reproduces the independently commissioned 3.61 mm yaw release and executes the
fixed 150 g, 64-tick relay. It passes at 3.588634 N·m, 89.255585 kPa and
0.293310 mm terminal error, with no clipped commands. The sampled minimum
gap is 45.793064 mm.

The [coverage record](embodiment-wall-coverage-upper-yaw-relay-v7.json)
contains all 12 cases for the 3.60 mm design across three sampled thicknesses,
two fixtures and two resets. Under registered caps it selects 3.60 mm.
The 3.66 mm design has incomplete offset coverage. The
[selection certificate](embodiment-wall-selection-certificate-v1.json)
identifies the smallest stress margin, 23.799 Pa at the lower yaw indicator.
The smallest torque margin to 3.70 N·m is 0.111366 N·m at the upper original
relay. Under the combined 91.7 kPa and 3.59 N·m caps, neither design is
selected. The tighter stress limit excludes 3.60 mm.

The grid does not bound the continuous tolerance interval. Full-batch duty,
unseen tasks, manufacturing variation beyond these samples and hardware
performance remain unverified.

[Execution report](embodiment-upper-wall-yaw-relay-v1.json).
Reproduce the simulation with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_upper_wall_yaw_relay`.
Rebuild the certificate with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_wall_selection_certificate`.

[Bobbin-rack admission](bobbin-rack-transfer.md) records a rejected target family with no policy or dynamics outcome.
