# Geometry-first relay-cover transfer

The [experiment](../../projects/manipulator/embodiment_relay_cover_transfer.py)
registers eight corners of a 24 mm cube centered at [446, 137, 50] mm
in the arm base frame. Historical goal separation, training-delta separation
and reach bounds are checked on both commissioned arms. The first jointly
eligible corner in lexicographic order is selected before policy inference.

Four of eight corners qualify. The selected [434, 125, 38] mm target is
35.014 mm from the nearest historical goal and 58.633 mm from the nearest
training goal. The frozen policy issues commands for both arms. From their
own achieved releases, both pass the 64-tick, 150 g simulation without
clipping.

| Forearm wall | Tracking error | Peak requested torque | Peak task stress | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| 3.60 mm | 0.293311 mm | 3.586590 N·m | 89.429066 kPa | 45.793061 mm |
| 3.66 mm | 0.293303 mm | 3.598839 N·m | 88.402922 kPa | 45.793079 mm |

The lighter 3.60 mm design is selected under the registered gates. The
[archive](embodiment-relay-cover-transfer-v1.json) retains all candidate
checks, source hashes, release identities and task traces. The releases come
from the alternate-reset commissioning study. This is one geometry-selected
synthetic point with a shared policy and reset family. Contact sensing,
physical assembly and broader fixture generalization remain untested.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_relay_cover_transfer
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_relay_cover_transfer.py
```

Full simulation can take several minutes. Focused tests validate the pinned
archive without repeating the simulation.
