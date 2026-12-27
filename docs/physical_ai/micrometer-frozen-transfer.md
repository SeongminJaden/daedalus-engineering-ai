# Frozen design selection on a different inspection fixture

The [transfer archive](embodiment-micrometer-frozen-transfer-v1.json) seals
minimum-mass design choices using only the lattice and high-datum approach
motions. The inclined micrometer fixture is opened after selection. The
target-only oracle assumes the achieved high state is already available.
The actual target traces inherit that state, so this is a retrospective
fixture split with shared state lineage.

| Per-mark limits | Frozen choice | Fixture outcome |
| --- | --- | --- |
| 92 kPa, 3.70 N·m | 3.59 mm | Pass, zero target-only mass regret |
| 91.5 kPa, 3.70 N·m | 3.61 mm | Pass, 1.659 g above the target-only oracle |
| 91.5 kPa, 3.58 N·m | 3.61 mm | Exceeds target torque by 0.000472 N·m |
| 90 kPa, 3.70 N·m | Abstain | The 3.61 mm design passes the target alone |

At the joint reserve limit, the 3.59 mm design passes the target alone but
fails the approach stress budget. The four limit settings reuse the same
simulated motions. They are not four independent experiments. No new plant
runs, policy training or hardware measurements were performed.

The selector checks source hashes, seals its decision before reading the
fixture archive and verifies the achieved state at scoring. Missing target
evidence leaves oracle regret undefined.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_micrometer_frozen_transfer
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_micrometer_frozen_transfer.py
```
