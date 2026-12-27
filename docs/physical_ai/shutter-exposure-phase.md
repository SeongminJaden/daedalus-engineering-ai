# Shutter exposure phase sensitivity

The [phase screen](../../scripts/screen_shutter_exposure_phase.py) uses the
[fixed-ray intersection interval](shutter-ray-intervals.md) to assess periodic
camera exposures. It assumes a rectangular exposure lasting half a frame
period and an unknown frame-center phase.

| Frame rate | Exposure | Phases with a fully intersected exposure |
| --- | ---: | ---: |
| 30 Hz | 16.667 ms | 64.67% |
| 60 Hz | 8.333 ms | 100% |

A full exposure fits when its center lies at least half an exposure from
each end of the common interval. The width of this center window, reduced
modulo the frame period, determines the fraction of possible phases covered.
At 60 Hz the window exceeds one period, so every phase has at least one
qualifying frame center within this interval.

The [report](shutter-exposure-phase-v1.json) records the assumptions and
source identity. This is a shutter-only condition on 25 fixed rays during the
studied plateau. Other occluders, actual camera shutter timing, rendered
coverage and detection are unmeasured. No GRENETA run was issued.

```sh
env -u PYTHONPATH .venv/bin/python -m scripts.screen_shutter_exposure_phase
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_shutter_exposure_phase.py
```
