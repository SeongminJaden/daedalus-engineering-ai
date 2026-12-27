# Stereo correspondence controls for 3DGS

The [local control](beta-stereo-correspondence-controls-v1.json) uses the authored inspection-cell splats and the fixed synthetic pinhole rig. It checks matched image points using the fundamental matrix and Sampson residual. The identity has 378 matches with maximum residual below 3e-14 px. Swapping one plate and one guard correspondence in the second view produces two residuals above 1 px, with a maximum of 13.451 px.

A separate wrong match shifted 2 px along its epipolar line has a residual below 1e-14 px but a 12.368 mm reconstructed position error. Epipolar consistency alone cannot establish correspondence correctness. Retain known identities and independently check reconstruction when available.

WEB editor and APP camera conversion are separate workflows. These synthetic controls establish neither service behavior nor a supported camera-file format. No upload, run or credit charge occurred.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_3dgs_stereo_correspondence
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_3dgs_stereo_correspondence.py
```
