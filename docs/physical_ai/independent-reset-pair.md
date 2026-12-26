# Paired commissioning from an alternate folded reset

The [experiment](../../projects/manipulator/embodiment_independent_reset_pair.py)
fixes a +0.04 rad base-yaw offset on the folded reset, zero initial speed,
a 150 g payload and the reused indicator goal. Each design runs its own
64-tick movement and 16-tick hold before the 64-tick task. The task starts
from the achieved release, including velocity and reference state. Failed
commissioning gates block the task.

| Forearm wall | Tracking error | Peak requested torque | Peak task stress | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| 3.60 mm | 0.144182 mm | 3.558537 N·m | 91.795157 kPa | 51.758223 mm |
| 3.66 mm | 0.144136 mm | 3.570573 N·m | 90.730392 kPa | 51.758225 mm |

Both simulated tasks pass with zero clipped commands. Their commissioning
and release hashes differ from the archived controls. The [trace archive](embodiment-independent-reset-pair-v1.json)
retains the protocol digest, achieved states, gates and traces.

This adds start-state evidence for one reused goal. It does not establish
a fixture-independent holdout, a population success rate, continuous stock
clearance or physical robot performance. The full simulation can take several
minutes. Focused tests verify the pinned archive without rerunning it.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_independent_reset_pair
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_independent_reset_pair.py
```
