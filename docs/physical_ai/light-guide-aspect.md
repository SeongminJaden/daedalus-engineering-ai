# Equal-perimeter forearm on the light-guide task

The [section experiment](../../projects/manipulator/embodiment_light_guide_aspect.py)
tests one predeclared 50 × 70 × 3.5 mm forearm with the AK80 drive.
The candidate is commissioned from folded rest using the registered movement
and hold. It then receives the frozen policy on the same two-goal task,
125 g payload and fixed deadlines. The second goal requires a passing
first-goal handoff.

Commissioning passed. The entry reached 0.50748 mm terminal error with
3.43418 N·m peak requested torque, no clipping and 52.0271 mm minimum
sampled stock gap. Peak stress was 95.5882 kPa, exceeding the 92 kPa cap
by 3.5882 kPa. The witness was blocked and its torque remains unknown.

The [3.6 mm rectangular section](light-guide-witness.md) passes entry
and fails the witness torque cap. The [aspect trace](embodiment-light-guide-aspect-v1.json)
preserves this alternative's failed entry and the blocked suffix. Both
comparisons are exploratory synthetic simulations with sampled stock checks.
No hardware qualification is implied.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_aspect
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_aspect.py
```
