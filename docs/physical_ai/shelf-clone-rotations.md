# Rotating synthetic displacement lessons before shelf entry evaluation

The gain-one Cartesian teacher gives the same displacement label if the input displacement and label undergo the same rotation. At each of the eight registered training TCP positions, apply all 24 proper rotations that map the Cartesian axes onto themselves. Keep the original twelve terrace and dogleg transitions. Every rotated lesson receives weight 1/24, so the 204 records have the same total weight of 20 as the previous fit. Use the original ridge coefficient and convex-hull gate. Only ideal Cartesian labels are rotated; the construction supplies no robot poses at the new targets.

Freeze the fit before loading the reused shelf request. Preserve its joint seed, design hash and checkpoint lineage. Reject any training goal matching a shelf waypoint or any training displacement matching the entry request within 1 picometre. The signed-permutation group and all training poses are independent of the shelf coordinates. The choice to explore augmentation followed the earlier shelf abstention, so this is exploratory.

The original gate and the eight-lesson augmentation abstained, with maximum signed facet distances of +51.808 and +4.390 mm. The rotated fit put the request 4.582 mm inside its hull. It issued (480.003633, 169.999984, −39.997822) mm, a command-to-goal distance of 4.236 µm. A training-scaled 139.642 mm positive-X control still abstained. This single issued command has no associated joint trajectory, tracking result or physical feasibility assessment.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_rotations > /tmp/shelf-rotations.json
cmp /tmp/shelf-rotations.json docs/physical_ai/embodiment-shelf-clone-rotations-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_rotations.py
```
