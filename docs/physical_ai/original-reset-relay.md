# Complete reset and fixture comparison

The [original-reset relay study](../../projects/manipulator/embodiment_original_reset_relay.py)
runs the fixed relay target from each arm's own original commissioned
release. The frozen policy, 150 g payload, 64-tick deadline and registered
limits are unchanged. Together with the [conditional contrasts](reset-fixture-contrasts.md),
this supplies all four reset-by-fixture cells for each arm.

| Wall | Relay torque | Peak stress | Terminal error | 3.59 N·m reserve |
| --- | ---: | ---: | ---: | --- |
| 3.60 mm | 3.586590 N·m | 89.429 kPa | 0.293313 mm | Pass |
| 3.66 mm | 3.598839 N·m | 88.403 kPa | 0.293304 mm | Exceeded |

Both motions pass the original gates without clipping. The yaw-minus-original
difference in fixture torque contrasts is approximately 0.000000060 N·m
for each arm. This deterministic comparison supports the observed fixture
association at these two resets. It provides no estimate of variability,
full-batch duty or hardware performance.

[Hash-bound report](embodiment-original-reset-relay-v1.json). Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_original_reset_relay`.

[Four-cell selection](four-cell-choice.md) retains unknown cells and compares explicit stress and torque caps.
