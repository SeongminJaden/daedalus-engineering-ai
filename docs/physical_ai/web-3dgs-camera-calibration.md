# Synthetic 3DGS camera calibration control

The [projection screen](../../scripts/screen_3dgs_camera_calibration.py)
projects the authored 378-splat inspection cell with two local pinhole
cameras. A 5 mm world-X translation moves each camera and its target
together, retaining its orientation. The first-order projected covariance
uses the pinhole Jacobian for isotropic Gaussians and constant SH color.

The front and oblique views show guard-center RMS shifts of 0.665 and
0.584 pixels. RGB mean absolute errors are 0.01967 and 0.01955 on a
0–1 scale. These are synthetic projections at 96 × 96 pixels. The screen
does not model full 3DGS rendering, capture calibration or mesh conversion.

The [control report](web-3dgs-camera-calibration-v1.json) records the local
rig and perturbation. The rig schema is a local research format. GRENETA
camera-file compatibility and service results remain unverified.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_3dgs_camera_calibration`.

## Local calibration observability

The [linearized screen](../../scripts/screen_3dgs_camera_observability.py)
uses known synthetic center correspondences to assess six camera pose
parameters and a shared focal scale. It reports singular values after
scaling translations by 1 mm, rotations by 1 mrad and log focal length by
0.01. Values are normalized by the square root of the point count.

Both views have numerical rank seven on the plate, guard and full fixture.
The guard-only condition numbers are 543 and 438, compared with 105 and 88
for the plate. The smaller guard provides weaker conditioning under these
scales. The [spectrum record](web-3dgs-camera-observability-v1.json) assumes
exact correspondences and excludes occlusion, detection noise and lens
distortion. It does not establish real camera calibration accuracy.

## Stereo registration

The [stereo control](../../scripts/screen_3dgs_stereo_registration.py)
triangulates exact synthetic center correspondences from both pinhole views.
With matched calibration the maximum position error is below 10⁻⁸ mm.
Moving only the first assumed camera by 5 mm produces 4.189 mm RMS guard
position error, while the fitted reprojection RMS is 0.0684 pixels.
A small reprojection residual alone can conceal a spatial registration error.

The [record](web-3dgs-stereo-registration-v1.json) uses known correspondences
and ideal pinhole geometry. It excludes detection, occlusion, real calibration
and AeroPyle conversion. Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_3dgs_stereo_registration`.

## Paired mesh surface control

The [local comparator](../../scripts/compare_3dgs_mesh_pair.py) measures one-sided distances from the 378 authored splat centers to each supplied triangle surface in the source world frame. It groups plate, rail and guard coverage at 5 mm. The [synthetic control](web-3dgs-mesh-pair-control-v1.json) contains 98 fewer covered guard centers in the deliberately damaged mesh and no change to plate or rail coverage. The two meshes are constructed locally and are not converter outputs.

The camera-present and camera-absent labels describe the caller’s declared conditions. A future comparison requires matching source, build, settings, coordinate frame and verified camera provenance. One-sided distances cannot detect extra surfaces. An area-weighted face-centroid distance to the nearest source center flags surface beyond 15 mm as a proxy. It is sensitive to source density and triangle size, and cannot establish topology, appearance or a causal camera effect. APP and WEB service behavior remains unverified.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.compare_3dgs_mesh_pair --control
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_compare_3dgs_mesh_pair.py
```

A synthetic extra-triangle test preserves all center coverage while flagging 0.5 m² of distant surface with the centroid proxy. This sampled proxy is not a certified surface distance.

## Declared paired conversion review

The [receipt reviewer](../../scripts/review_3dgs_mesh_pair.py) checks the source and output hashes, distinct run IDs, matching build, preset and settings, declared world frame and camera-file identity before running the mesh comparison. APP additionally requires distinct declared closed cloud receipts. This does not authenticate the service or establish that the supplied camera format is supported.

The private manifest contains `receipts` keyed by `present` and `absent`, `meshes` mapping those keys to GLB paths, `camera_file` pointing to the supplied camera file, and for APP a `clouds` mapping from session IDs to receipt paths. Paths are relative to the manifest. Each declared receipt uses the beta receipt schema and adds `camera_mode`, `camera_sha256` (null for absent), `frame=fixture_world_m` and `units=m`. APP receipts also identify the cloud session, run and receipt hash. Check real frame conversion and provenance manually before interpreting results. The [tests](../../tests/test_review_3dgs_mesh_pair.py) use synthetic receipts and local meshes only.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_3dgs_mesh_pair PRIVATE_MANIFEST.json
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_3dgs_mesh_pair.py
```

## Synthetic camera bundle

The [camera bundle](../../artifacts/beta/synthetic-camera-bundle/inspection-cell-colmap-v1.zip) contains the authored PLY, two synthetic PNG projections and a COLMAP text sparse model with 378 exact center tracks. The image poses use world-to-camera transforms. The [validation record](synthetic-camera-bundle-v1.json) reports a maximum reprojection residual below 4 × 10⁻¹⁴ px. These are ideal synthetic correspondences and approximate splat renderings.

The bundle is a local format example. AeroPyle camera-file support and capture requirements remain unverified. No upload or conversion is claimed. The builder refuses to overwrite an existing output file.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.build_synthetic_camera_bundle
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_build_synthetic_camera_bundle.py
```
