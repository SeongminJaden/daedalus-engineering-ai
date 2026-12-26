# Face-diagonal augmentation for cartridge targets

The [adapter study](../../projects/manipulator/embodiment_cartridge_diagonal_adapter.py)
adds 12 signed face-diagonal directions at the existing cube training radius.
Labels follow the checked isotropic synthetic teacher rule. The parent training
rows and model are hash-bound. The resulting linear map and support hull are
frozen before scoring the authored cartridge-retainer marks.

| Evaluation | Parent commands | Adapted commands |
| --- | --- | --- |
| New cartridge marks | 1 / 2 | 2 / 2 |
| Reused dowel marks | 1 / 2 | 1 / 2 |

The second cartridge request was 1.174418 mm outside parent support and
0.998087 mm inside the new hull. The second reused dowel request remains
1.813898 mm outside the new hull. Existing parent commands are preserved.

The [report](embodiment-cartridge-diagonal-adapter-v1.json) includes the
training lineage, fixture seal, support margins and abstentions. The new
marks share a simulated release and a synthetic teacher family with training.
This is command coverage, not a learned physical policy success rate. Tracking,
torque, stress, clearance and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_cartridge_diagonal_adapter
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_cartridge_diagonal_adapter.py
```
