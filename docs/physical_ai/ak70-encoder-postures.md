# Alternate postures for the loaded encoder target

After the [110 g commissioning](ak70-loaded-task-pair.md), the encoder target
fails the stationary holding-torque gate. Four registered position-only IK
seeds share the same target, frozen policy command, achieved release and
physical limits. Tool orientation is unconstrained.

| Seed | Holding demand | Static result |
| --- | ---: | --- |
| Carried | 3.748755 N·m | Fail |
| Wrist pitch minus | 3.749456 N·m | Fail |
| Wrist pitch plus | 3.745928 N·m | Fail |
| Reflected elbow | 3.733030 N·m | Fail |

The reflected elbow reaches the point with 0.0107 mm error and 90.283 kPa
modeled stress, with 64.308 mm minimum sampled stock gap. Its holding demand
still exceeds the 3.700 N·m cap by 0.033030 N·m. No candidate is selected.
These four seeds do not prove global infeasibility. Connection, dynamic
tracking and hardware performance remain unassessed.

[Evidence](embodiment-ak70-encoder-postures-v1.json) retains all seeds and
endpoint gates. Reproduce with
`.venv/bin/python -m projects.manipulator.embodiment_ak70_encoder_postures`.
