# Tray-rim inspection standoff

The [registered result](embodiment-frame-tray-rim-handoff-v1.json) starts after the achieved label-roll and drain-collar sequence. The next synthetic target is the east rim midpoint of the same tray, 15 mm above the rim, at (435, 110, 165) mm in the robot base frame.

The 62.694 mm request passes the historical separation guard (44.159 mm) and training-displacement separation guard (21.989 mm). Both frozen policies issue the same command and position IK reaches it. The start passes static checks. The target requires 97.303 kPa against a 92 kPa stress cap, so the movement is withheld. No third rollout or qualified end state exists.

This is a geometric standoff and static beam-model calculation. Inspection sensing, contact, fluid behavior and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_tray_rim_handoff
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_tray_rim_handoff.py
```
