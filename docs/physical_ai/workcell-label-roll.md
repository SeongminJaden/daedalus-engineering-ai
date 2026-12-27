# High-detail workcell with a label-roll fixture

The [source manifest](workcell-label-roll-source-v1.json) describes one procedural GLB. It preserves the 499,146-triangle workcell and appends a separate bench, pedestal, arbor, spool and two jaws. The resulting scene contains 505,338 triangles and 153 nodes. The source is synthetic and may be regenerated locally.

The exported spool's sampled mid-plane bore and the arbor's maximum vertex radius give a conservative centered radial clearance of 19.149 µm. This is a fixed-axis geometric screen. It does not establish full-depth insertion, contact, compliance or manufacturing feasibility.

The [camera screen](workcell-label-roll-camera-v1.json) samples 16 points on the top bore lip. The overhead view has 0 clear samples and the oblique view has 9. The arbor occludes the remaining samples. These are double-sided geometric rays in a specified pinhole camera, with no lighting, rendered detection or real camera measurement.

The manifest checks available archived input hashes and scene fingerprints. It does not verify the live job list. The candidate has no verified quote, account balance or service result. Before any WEB submission, check the authenticated job list, existing issues, current quote, balance and outstanding jobs. Only one file may be submitted after those checks. APP entitlement, cloud GPU eligibility and cost remain unverified.

The APP payload figure is a hypothetical packed-accessor and RGBA8 mip estimate. It excludes runtime overhead and does not predict VRAM or cloud charges.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_workcell_label_roll --output-dir NEW_DIRECTORY
OPENBLAS_NUM_THREADS=1 python -m scripts.prepare_workcell_label_roll --verify-dir NEW_DIRECTORY
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_label_roll_camera
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_workcell_label_roll.py
```
