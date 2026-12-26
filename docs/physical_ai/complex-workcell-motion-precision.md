# Precision and motion in the same synthetic workcell

The [local audit](../../scripts/check_workcell_motion_precision.py) applies
12-bit and 14-bit position rounding to the static bushings of the animated
002 workcell. The 14-bit choice is taken from the pinned static transfer
record. The source animation and the same two named translation tracks are
checked independently of the bushing metric.

| Candidate | Changed sampled clearance signs | Maximum metric change | Track error |
| --- | ---: | ---: | ---: |
| 12 bits | 864 | 7.243 µm | 0 mm |
| 14 bits | 0 | 1.608 µm | 0 mm |

Both candidates retain float32 GLB positions and have 3,345,576 GLB bytes.
Their local zlib level-9 streams are 1,319,049 and 1,349,991 bytes,
respectively, versus 1,357,648 for the animated source. These stream sizes
do not represent a deployed codec or a service result.

The [record](complex-workcell-motion-precision-v1.json) compares sampled
clearance against the registered static controls and translation tracks over
the source interval. It does not verify rendering, playback, collision
freedom or service output.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_workcell_motion_precision
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_motion_precision.py
```
