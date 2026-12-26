# APP return evidence packet

The [packet builder](../../scripts/build_app_return_evidence.py) dispatches
one supplied GLB to the matching pinned source audit. Choose bin, cable, color,
conveyor, inspection or louver. Tolerance units depend on the case. Color
requires an integer encoded RGB level, inspection uses encoded contrast levels,
and the geometric cases use millimetres.

```sh
.venv/bin/python -m scripts.build_app_return_evidence color RETURNED.glb --tolerance 2
.venv/bin/python -m pytest -q tests/test_build_app_return_evidence.py
```

The packet retains the local measurements and file hashes. Service provenance,
elapsed time and credit debit remain empty until independently documented.
Keep the actual build, preset, receipt and screenshots with the manual report.
The builder does not upload files or authorize an APP run.

### Local resource inventory

The refined gripper has 11,520 declared triangles in 145,028 bytes. The coarse control has 180 triangles in 4,408 bytes. The audit counts declared meshes and nodes, including unreferenced nodes. These file measurements do not predict GPU time or service credits.

### Workpiece yaw

The [yaw control](app-gripper-yaw-control-v1.json) screens a 38.5 mm rigid workpiece at sampled jaw sections. The centered pose has 0.250 mm minimum projected clearance. At either ±1° about the registered pivot, the minimum becomes −0.626 mm. The strip model omits end geometry and contact mechanics. No APP run is implied.

### Workpiece pitch

The [pitch control](app-gripper-pitch-control-v1.json) screens a 12 mm rigid slab at sampled jaw sections. Minimum projected height overlap falls from 12 mm centered to 1.814 mm at ±15°, below the 2 mm screen. Finite ends and contact mechanics remain unassessed. No APP result is implied.

### Single-axis pose limits

The [pose envelope](app-gripper-pose-envelope-v1.json) brackets the first sampled failure for each sign of yaw and pitch. For this rigid slab model the 0.2 mm insertion margin crosses near 0.0573° yaw and the 2 mm height overlap crosses near 14.795° pitch. The calculation checks a coarse grid before refining the crossing. Combined rotations and continuous geometric clearance remain unassessed.
