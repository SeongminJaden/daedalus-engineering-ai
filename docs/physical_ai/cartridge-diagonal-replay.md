# Dynamic replay of the face-diagonal adapter

The [paired replay](../../projects/manipulator/embodiment_cartridge_diagonal_replay.py)
compares the parent and adapted commands on the [cartridge fixture](cartridge-diagonal-adapter.md).
Each mark begins independently at the same achieved 3.56 mm arm release.
The common first command is executed once. The second is issued only by
the adapted policy. Each trial has a 0.5 s deadline and a 125 g payload.

| Mark | Terminal error | Peak requested torque | Peak stress | Minimum sampled stock gap |
| --- | --- | --- | --- | --- |
| 1, shared | 0.488 mm | 3.576 N·m | 90.826 kPa | 51.721 mm |
| 2, adapted | 0.579 mm | 3.642 N·m | 90.692 kPa | 51.768 mm |

Both unique simulations passed the registered gates without command clipping.
The parent passed one of two marks and abstained on the second. The adapted
policy passed two of two. The [trace archive](embodiment-cartridge-diagonal-replay-v1.json)
preserves the shared execution key, release, limits and failure to issue.
The fixture was used for command evaluation before this replay. These are
independent simulated marks, not an ordered route or hardware measurements.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_cartridge_diagonal_replay
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_cartridge_diagonal_replay.py
```
