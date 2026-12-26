# Bushing-plate split exclusion

The [registered plate](../../projects/manipulator/embodiment_bushing_plate_gate.py)
places bore centers at (420, 206, 50) and (420, 206, 70) mm in the robot
base frame. Both fail the 20 mm historical-goal separation rule. Their nearest
prior goal is (424, 211, 65) mm, at distances 16.310 and 8.124 mm.

The [report](embodiment-bushing-plate-gate-v1.json) retains all four
design-by-mark slots as excluded. No policy query, IK or dynamic rollout
was made. All gate scores remain unassessed. The fixture is preserved
without replacing its targets after observing the exclusion.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_bushing_plate_gate
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_bushing_plate_gate.py
```
