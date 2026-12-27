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
