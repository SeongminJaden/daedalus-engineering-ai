# Retimed second return

The [retimed experiment](../../projects/manipulator/embodiment_heavy_second_return_retime.py)
uses the same achieved relay state and target as the failed 250 ms return.
It tests one 1.5 s schedule on the 3.66 mm design. The longer schedule adds
1.25 s to the batch.

| Counterfactual quantity | Result |
| --- | ---: |
| Peak modeled stress | 89.003 kPa |
| Final tool error | 0.660 mm |
| Tool error at the old deadline | 58.123 mm |
| Shoulder peak / return RMS | 3.635 / 3.540 N·m |
| Conditional 9.5 s prefix RMS | 3.5104 N·m |

The retimed motion passes local motion gates without clipping. The preceding
eight-second prefix already exceeds its illustrative budget, so operational
continuation remains withheld. The remaining 4.25 s would need aggregate
shoulder RMS at or below 3.4766 N·m to meet the revised whole-batch limit.
The achieved endpoint also differs from the archived indicator start.
No later task or physical hardware run was performed.

The [trace](embodiment-heavy-second-return-retime-v1.json) records the
protocol and conditional duty calculation.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_heavy_second_return_retime
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_heavy_second_return_retime.py
```
