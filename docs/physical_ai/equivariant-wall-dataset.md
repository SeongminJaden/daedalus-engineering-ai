# Paired policy-conditioned wall dataset

The [versioned export](embodiment-equivariant-wall-dataset-v1.json) contains
a design-selection partition, a recorded output, and separate transfer and
control evidence. The selection partition binds the frozen policy, two design
identities, commissioning and mark metrics, command and trace hashes, task
roles, units and physical caps. Manifold was previously a transfer task and
is now reused for selection. Reed-switch is evaluation-only in this export.

The [consumer](../../projects/manipulator/embodiment_equivariant_wall_dataset.py)
reconstructs the wall choice from the selection partition without reading
simulation archives or running a plant. It verifies the canonical export and
selection hashes. This version accepts the registered packet only. It is a
reproducible reference for future dataset consumers, not a general-purpose
validator for arbitrary new data.

The reconstructed choice is 4.1 mm. The 4.0 mm design exceeds the stress cap
on manifold. The 4.1 mm reed-switch route has one passed mark and one
excluded mark. The 4.0 mm transfer result is null. Neither spacer control
can reuse an archived trajectory because the frozen policy abstains.

```sh
.venv/bin/python -m projects.manipulator.embodiment_equivariant_wall_dataset > /tmp/wall-dataset.json
.venv/bin/python -m projects.manipulator.embodiment_equivariant_wall_dataset --consume /tmp/wall-dataset.json
.venv/bin/python -m pytest -q tests/test_embodiment_equivariant_wall_dataset.py
```
