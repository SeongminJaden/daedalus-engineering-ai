# Label-roll dynamic verification

The [replay](embodiment-frame-label-roll-replay-v1.json) binds the [diagonal curriculum](frame-diagonal-cube-transfer.md), short-arm plant and achieved commissioning release. The two cube policy variants issue the same command, so one 32-tick closed-loop simulation covers both.

The movement completes without clipping but fails three gates. Final tracking error is 1.637 mm against 1 mm, peak requested torque is 3.920 N·m against the 3.70 N·m reserve, and beam stress is 95.672 kPa against the 92 kPa reserve. Minimum sampled stock gap is 23.198 mm. No qualified end state is returned. The signed-axis baseline remains abstained.

The result is a synthetic model replay at the fixed one-second horizon. It is not a hardware measurement or a contact simulation. Retiming or adaptation requires a separately declared experiment.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_label_roll_replay
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_label_roll_replay.py
```
