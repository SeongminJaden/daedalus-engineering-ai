# Paired continuation episode panel

The [versioned panel](embodiment-continuation-episode-panel-v1.json) joins two wall designs, three clocks and two tasks. It contains four executed micrometer development continuations, one locator geometry exclusion and seven unobserved cells. All rows share one lineage group. Unexecuted rows retain null outcomes and metrics. The excluded locator is not a failed dynamic rollout.

The simulator-free selector reads development rows only. With a 6.5 s deadline, 91.5 kPa stress cap and 3.58 N·m torque cap, the 3.61 mm / 72-tick option minimizes route time at 6.25 s. The 3.61 mm / 80-tick option minimizes full-route peak requested torque at 3.568114 N·m. Its route takes 6.50 s. The 72-tick locator is excluded before inference and the 80-tick locator is unobserved. Neither establishes transfer. At 6.0 s no observed option passes all caps.

Metrics include the fixed prefix. Preserve the shared lineage group when splitting. These are reused synthetic simulations with a frozen policy, no independent commissioning or hardware labels.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_continuation_episode_panel
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_continuation_episode_panel.py
```
