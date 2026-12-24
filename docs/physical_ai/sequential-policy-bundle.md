# Reloading the frozen short-arm sequential policy

The [versioned JSON bundle](embodiment-sequential-policy-bundle-v1.json) contains the three-by-three fitted weight matrix, training displacement support, convex-hull planes, short-arm design digest and training provenance. Its 28 synthetic teacher samples contain 27 distinct displacements. The two evaluation waypoint requests remain in the [parent study](sequential-policy-augmentation.md). Export copies the fitted model and builds its support planes from training displacements only.

The inference runtime needs Python and NumPy. Supply the matching design digest and achieved TCP and goal coordinates in metres in the arm base frame. The gate evaluates the maximum signed hull-plane distance of the requested displacement. At or below the recorded tolerance of 10⁻¹² m it emits a Cartesian target. Outside support it returns a null command. Invalid inputs or a changed artifact raise an error.

| Recorded waypoint | Signed hull-plane distance (mm) | Reloaded Cartesian target |
|---|---:|---|
| 1 | −12.390227 | Exact archived float64 triplet |
| 2 | −21.103438 | Exact archived float64 triplet |

The checks replay two saved requests including the achieved first-waypoint observation used for the second request. They assess serialization and inference on one synthetic route. They add no plant execution or evidence of physical performance.

## Reproduction

Use the parent study's commands to obtain its pinned report. Rebuilding the support planes uses SciPy. The issue command can run from a copied module and JSON file with the explicit bundle path.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_policy_bundle export /tmp/daedalus-sequential-augmentation.json | cmp - docs/physical_ai/embodiment-sequential-policy-bundle-v1.json
.venv/bin/python -m projects.manipulator.embodiment_sequential_policy_bundle verify /tmp/daedalus-sequential-augmentation.json
.venv/bin/python -m projects.manipulator.embodiment_sequential_policy_bundle issue 986df4fc219479683d608ea8c00b538948a5daf06a90ff2f83a6e4c633291a5e --tool 0.5304179398260667 0.16919059066373035 -0.010609773470709172 --goal 0.512 0.162 0.002
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_policy_bundle.py
```

The 5,117-byte bundle has SHA-256 `dee7d95cbb16bfcdd1031057280f7a8ffd77eae85d9240e6d72cdaa2ad19bc3c`. Reload verifies its byte digest and the canonical model digest before exposing inference.
