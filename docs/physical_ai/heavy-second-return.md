# Counterfactual second return

The [registered second-return study](../../projects/manipulator/embodiment_heavy_second_return.py)
carries the fresh relay's achieved position, velocity and reference into the
250 ms return to the heavy arm's own indicator release. Operational
continuation is withheld because the preceding eight-second prefix already
exceeds its illustrative RMS budget.

| Simulated counterfactual quantity | Result |
| --- | ---: |
| Peak requested torque | 8.043 N·m |
| Clipped command ticks | 5 of 8 |
| Peak modeled stress | 150.141 kPa |
| Final tool error | 6.389 mm |
| Return shoulder RMS | 3.553 N·m |
| Conditional 8.25 s prefix RMS | 3.5063 N·m |

The return fails the 92 kPa stress and 1 mm tracking caps. The reference
matches the target but the achieved state does not. No subsequent task
was run. The remaining 4.25 s would require an aggregate RMS no greater
than 3.488 N·m to meet the whole-batch budget arithmetically. This bound
does not establish a feasible continuation.

The [trace](embodiment-heavy-second-return-v1.json) records the source
identities and conditional duty calculation. No hardware measurement is
claimed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_heavy_second_return
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_heavy_second_return.py
```
