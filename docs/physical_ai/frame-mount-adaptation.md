# Synthetic mounting correction for the frame adapter

The [experiment](../../projects/manipulator/embodiment_frame_mount_adaptation.py) fits a proper local rotation from 12 hash-pinned training demonstrations and their archived teacher labels. The parent policy gain and support radius stay fixed. A synthetic 15° local yaw remount and an unchanged-mount control are evaluated in a differently oriented jig. The 18 evaluation lessons are excluded from fitting and were used in earlier studies.

| Mount | Frozen mean command error | Adapted maximum command error | Commands issued |
| --- | ---: | ---: | ---: |
| Unchanged | Floating-point precision | Floating-point precision | 18/18 per method |
| 15° yaw | 17.153 mm | 3.13 × 10⁻¹⁴ mm | 18/18 per method |

The correction assumes noiseless relative displacement observations, a known tool position and the same teacher. It does not measure tracking, hardware calibration, design-conditioned performance or independent task generalization. Out-of-radius commands abstain. Tests replace evaluation labels to check that the fitted model remains unchanged and reject unobservable or reflected fits.

The [versioned report](embodiment-frame-mount-adaptation-v1.json) retains training and model seals, evaluation separation and per-lesson errors.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_mount_adaptation
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_mount_adaptation.py
```
