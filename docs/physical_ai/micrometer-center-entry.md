# Micrometer center: achieved-state admission

The [center-entry record](embodiment-micrometer-center-entry-v1.json) checks whether the 3.60 mm arm can inherit the achieved high-datum state needed for the 72-tick micrometer continuation. The commissioned yaw hold is verified, but neither the lattice entry nor the high-datum continuation exists for this exact arm identity in the pinned archives.

The 3.59 and 3.61 mm endpoint controls each reproduce their own 64-tick lattice and 64-tick high-datum handoff. Their states cannot be substituted for the center. At least three new rollouts are required to reach and evaluate the center suffix, assuming both prefix gates pass. The center remains unknown. No policy query or simulation was run in this check.

The endpoint results support only the discrete decisions in the [wall study](micrometer-wall-pair.md). They do not certify the manufacturing interval or physical hardware.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_micrometer_center_entry
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_micrometer_center_entry.py
```
