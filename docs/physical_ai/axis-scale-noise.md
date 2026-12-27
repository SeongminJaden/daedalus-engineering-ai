# Axis-scale calibration with sensor noise

The [paired study](embodiment-axis-scale-noise-v1.json) applies the registered axis scales and independent 1 mm Gaussian noise to each local displacement component. One calibration uses 32 clean training lessons. The other uses one noise draw per training lesson with seed 6101. Both are sealed before evaluation.

Four distinct evaluation seeds apply the same observations to frozen, clean-calibrated and noise-trained policies. They reuse the same 18 previously studied lessons, giving 72 observations per policy. All six variants issue 72 commands.

| Mean command error | Frozen | Clean-calibrated | Noise-trained |
| --- | ---: | ---: | ---: |
| Regression | 3.493 mm | 1.543 mm | 1.532 mm |
| Radial | 3.382 mm | 1.490 mm | 1.483 mm |

The small difference between calibrations does not establish a benefit from noise training. Only one training noise realization was tested. The seed ranges in the archive describe variation across four draws. No motion, physical sensor or hardware performance was measured.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_axis_scale_noise
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_axis_scale_noise.py
```
