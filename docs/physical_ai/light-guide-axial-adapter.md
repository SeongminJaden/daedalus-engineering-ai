# Axial augmentation after the light-guide abstention

The original policy's +Z support face ends at 18 mm. The authored entry
requires 21.003071 mm in +Z. The [adapter](../../projects/manipulator/embodiment_light_guide_axial_adapter.py)
checks scalar rotation equivariance by leaving out each of eight original
synthetic training corners. It adds six signed-axis rotations at the
original 31.177 mm radius, fits a linear displacement map and retains a
convex-hull support gate and a training-spacing check. The model and
training lineage are hashed.

The [report](embodiment-light-guide-axial-adapter-v1.json) reuses the
light-guide entry after its abstention was observed. The entry is
1.191089 mm inside the augmented support and the adapter issues the
authored Cartesian target. The zero command residual follows from the
synthetic translation teacher. It does not establish IK, tracking,
structural feasibility or hardware performance. The second mark remains
unassessed. This is exploratory adaptation on a reused task, with no new
independent validation.

```sh
.venv/bin/python -m projects.manipulator.embodiment_light_guide_axial_adapter
.venv/bin/python -m pytest -q tests/test_embodiment_light_guide_axial_adapter.py
```
