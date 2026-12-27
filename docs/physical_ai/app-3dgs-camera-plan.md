# APP camera-file trial preflight

The [local plan](../../scripts/plan_app_3dgs_camera_trial.py) records the
authored 378-splat source hash, two synthetic camera views and the local rig
hash. Both views contain all 378 centers at positive depth. The
[preflight](app-3dgs-camera-plan-v1.json) provides input evidence only.

The camera rig is a local pinhole schema. No capture camera provenance or
AeroPyle camera-file compatibility has been established. The official
feature notice describes camera files from a capture and automatic view
selection when no file is supplied. Obtain an authorized capture and verify
the supported format before treating this as a service test.

Host approval, APP history, cloud authorization and live billing remain
unverified. No APP run or cloud resource was used. Reproduce locally with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_app_3dgs_camera_trial`.

The [local observability control](web-3dgs-camera-calibration.md#local-calibration-observability)
shows how fixture choice changes the conditioning of synthetic camera
correspondences. It supplies no capture calibration or APP conversion result.

The optional `--observability` screen adds pose and focal conditioning
for the same synthetic source. Its [record](app-3dgs-camera-observability-plan-v1.json)
can identify weak geometric controls before a proposed trial. It assumes
known correspondences and does not verify real camera accuracy or vendor
compatibility. All authorization blockers remain in force.

The optional `--stereo` control adds synthetic triangulation sensitivity.
The [combined local preflight](app-3dgs-camera-stereo-plan-v1.json) was built
with `--observability --stereo`. A 5 mm pose error can produce millimetre
position errors despite a small reprojection residual. This is a synthetic
calibration check and supplies no APP conversion result.

The [paired mesh comparator](web-3dgs-camera-calibration.md#paired-mesh-surface-control) can score declared camera-present and camera-absent meshes locally after source-frame and provenance checks. Its synthetic control does not establish an APP conversion result.

[Declared paired conversion review](web-3dgs-camera-calibration.md#declared-paired-conversion-review) requires distinct closed cloud receipts. No APP run is claimed.

The [synthetic camera bundle](web-3dgs-camera-calibration.md#synthetic-camera-bundle) supplies locally validated example images and poses. Vendor compatibility and APP eligibility remain unverified.
