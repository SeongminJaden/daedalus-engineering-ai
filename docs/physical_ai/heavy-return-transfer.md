# Design-specific return under a matched clock

The [transfer experiment](../../projects/manipulator/embodiment_heavy_return_transfer.py)
repeats the 1.5 s, 150 g return on the 3.66 mm forearm. Each design uses
its own commissioning and achieved indicator endpoint, with the same task
limits and batch clock. The earlier 3.60 mm result remains in the
[stress diagnostic](indicator-return-attribution.md).

| Modeled quantity | 3.66 mm result |
| --- | ---: |
| Peak stress | 91.719 kPa |
| Stress margin against 92 kPa cap | 0.281 kPa |
| Final tool error | 0.209 mm |
| Minimum sampled stock gap | 51.725 mm |
| Shoulder peak / return RMS | 3.577 / 3.546 N·m |
| Measured prefix shoulder RMS | 3.492 N·m |

All return gates pass without clipping. Peak stress is 1.076 kPa lower
than in the 3.60 mm study. The prefix RMS is below the 3.50 N·m limit.
The achieved endpoint differs from the archived relay start by up to
0.001157 rad and 0.004481 rad/s. A fresh relay may initialize from the
achieved state. The archived execution cannot be reused as an exact match.

The [trace and protocol](embodiment-heavy-return-transfer-v1.json) retain
source hashes, endpoint states and beam samples. The remaining conditional
shoulder budget is 4.587 N²·m²·s for two short returns. Those returns and
full four-visit duty have not been simulated. No hardware measurement is
claimed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_heavy_return_transfer
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_heavy_return_transfer.py
```
