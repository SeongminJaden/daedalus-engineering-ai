# Gate occlusion from two inspection positions

The [local study](../../scripts/study_gate_camera_occlusion.py) reads the
[synthetic gate controls](workcell-gate-transfer.md). It casts segments from two
fixed positions to 35 cell centers on the pallet's local negative-Z face.
Only the gate's oriented bounding box is treated as an occluder.

At 0.53 s the low position has 35 occluded cells in the synchronized source
and 33 in the delayed control. It has no newly occluded cells under this comparison.
The raised position has zero occluded source cells and 33 newly occluded
delayed cells. At 0.5 and 0.6 s it reveals 24 and 20 newly occluded cells.
At 0.4 and 0.75 s neither view distinguishes the controls.
The [report](gate-camera-occlusion-v1.json) records all samples and source hashes.

This is a geometric visibility screen. It does not model lens properties,
other occluders, rendered pixels or continuous visibility. No service output
or physical camera measurement was obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_gate_camera_occlusion
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_camera_occlusion.py
```
