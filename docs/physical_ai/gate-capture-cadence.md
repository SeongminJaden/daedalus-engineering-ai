# Gate capture cadence sensitivity

The [cadence study](../../scripts/study_gate_capture_cadence.py) samples the
raised inspection view of the synchronized and delayed gate controls at
200 Hz. It then selects frames at 5, 10, 20 and 25 Hz, each at zero and
half-frame phase. Each count represents pallet face cells newly occluded
relative to the synchronized source at the same time.

| Rate | Zero-phase peak | Half-frame peak |
| --- | --- | --- |
| 5 Hz | 20 | 24 |
| 10 Hz | 24 | 35 |
| 20 Hz | 35 | 32 |
| 25 Hz | 31 | 34 |

The 200 Hz reference peaks at 35 cells. Its sampled nonzero interval runs
from 0.430 to 0.655 s. A 10 Hz capture can recover or underestimate that peak
depending on phase. A higher rate alone does not guarantee a larger observed
peak for these nonnested schedules.

The [report](gate-capture-cadence-v1.json) retains the discrete timeline and
each selected schedule. This is a geometric screen of synthetic bounds and
cell centers. The reference is sampled, with no continuous visibility,
exposure integration, renderer or physical camera measurement. No WEB or APP
service output was obtained.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_gate_capture_cadence
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_capture_cadence.py
```
