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

### Coupled pose screen

The [combined pose control](app-gripper-combined-pose-v1.json) clips a rotated rectangular slab against sampled jaw height spans using Rz(yaw) Rx(pitch). All nine combinations of ±0.05° yaw and ±14.7° pitch, including zero, pass the projected 0.2 mm gap and 2 mm overlap screens. The smallest reported gap is 0.206 mm and overlap 2.086 mm. The slab has no finite ends and no contact simulation is performed.

### Coupled pose return audit

The [return controls](app-gripper-pose-return-controls-v1.json) compare the nine registered yaw/pitch screens against the selected gripper. An inward jaw shift loses all nine passing poses. The audit accepts one local GLB and does not establish APP provenance or contact stability.

```sh
.venv/bin/python -m scripts.audit_app_gripper_pose_return RETURNED.glb
```

### Gripper detail selection

The [subdivision study](app-gripper-detail-choice-v1.json) compares 180, 720, 2,880 and 11,520 triangles. With an illustrative 1,000-triangle floor, it selects 2,880. The sampled functional and coupled-pose metrics match the refined reference. The selected file is 37,880 bytes. Midpoint subdivision preserves the underlying shape and adds no new physical detail. No GPU time or APP credits were measured.

```sh
.venv/bin/python -m scripts.choose_app_gripper_detail --output-dir artifacts/beta/gripper-detail-001
```


### Selected gripper preflight

The [local preflight](app-gripper-detail-preflight-v1.json) binds the 2,880-triangle, 37,880-byte candidate to its digest. All nine sampled poses remain within the local screen. Host entitlement, cloud eligibility and the live credit quote remain unverified. No APP output is recorded.

```sh
.venv/bin/python -m scripts.preflight_app_gripper_detail
```


### Selected gripper return screen

The [local controls](app-selected-gripper-controls-v1.json) combine topology, functional geometry, insertion margin and coupled-pose checks. The selected input passes. Moving one jaw inward causes all nine poses to fail. Run `.venv/bin/python -m scripts.audit_app_selected_gripper RETURNED.glb` for a local comparison. No APP result has been verified.

The [motion clearance-change screen](web-motion-evidence-packet.md#interval-minimum-clearance-change)
can be included in a declared APP motion receipt review. It uses local
surface bounds and does not verify cloud execution or licensing.

The [volume report controls](beta-volume-report-screen.md) can inform APP
report review of open and closed geometry. They use archived WEB meshes and
synthetic display fields, and do not constitute APP results.

The APP motion review can also request the [same-time clearance screen](web-motion-evidence-packet.md#same-time-clearance-change). The motion receipt must declare the matching `cloud_run_id` and cloud receipt hash. These checks bind declarations only. No APP output was evaluated.

The [static bushing support screen](workcell-bushing-support.md) can review a separately verified APP return of the registered 002 source. No APP output was evaluated.

The [bushing support screen](workcell-bushing-support.md) also measures signed projected COM margin. A synthetic overhang retains contact area while placing the COM outside the support hull. No service return was evaluated.

The [bushing acceleration controls](workcell-bushing-support.md#horizontal-acceleration) distinguish contact area from a quasi-static load-line margin. No service return was evaluated.

The static 002 return review now accepts the [bushing acceleration screen](workcell-bushing-support.md#horizontal-acceleration) with `--support-accel-xz`. This is a local assumption, not a service measurement.

The bound APP workcell pair reviewer can include the [002 support acceleration screen](workcell-bushing-support.md#horizontal-acceleration) after declared cloud and output identity checks. No APP output was evaluated.

The bound reviewer accepts `--support-direction-xz` for the [directional acceleration envelope](workcell-bushing-support.md#directional-acceleration-envelope). This is a local quasi-static screen. No service return was evaluated.

The bound reviewer can draft a [directional support capability finding](workcell-bushing-support.md#support-capability-finding-drafts) after receipt checks. Synthetic controls are not service defects.

APP remains unverified. The WEB-only [seating case](web-bushing-seat-case.md) does not authorize an APP run or establish APP history.

The [grating tube reviewer](app-grating-tube.md) binds declared cloud closure and output identity before measuring wall and volume. No APP output was evaluated.

The grating tube reviewer can draft a wall-loss finding from a bound return.
Open or unbound returns are excluded from this draft. The local synthetic
controls do not establish an APP defect.
