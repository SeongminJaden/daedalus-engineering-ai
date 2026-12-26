# Offset-bore policy coverage

The [replacement fixture](../../projects/manipulator/embodiment_offset_bore_gate.py)
preserves the [excluded plate](bushing-plate-gate.md). It ranks 24 fixed
25 mm translations by squared radius, descending X and ascending Y.
Sixteen pass the historical and training geometry exclusions for both arms.
The first eligible translation places the bores at (395, 206, 50) and
(395, 206, 70) mm. Selection does not use policy or simulation outcomes.

The frozen policy abstains on all four design-by-target requests. No IK,
dynamic rollout or demand-gate accuracy is established. The remaining
translations were not queried. The [report](embodiment-offset-bore-gate-v1.json)
retains the full selection roster and the four abstentions. A future study
should commission policy support on separate training data before registering
another held-out fixture. Keep this fixture in the evaluation record.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_offset_bore_gate docs/physical_ai/embodiment-bushing-plate-gate-v1.json
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_bushing_plate_gate.py tests/test_embodiment_offset_bore_gate.py
```
