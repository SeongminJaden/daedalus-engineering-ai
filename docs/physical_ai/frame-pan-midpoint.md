# Fixed midpoint admission control

The [registered midpoint](embodiment-frame-pan-midpoint-v1.json) halves the 151.413 mm direct pan request from the archived commissioning release. Each ideal segment is 75.706 mm. Two 32-tick segments were planned with achieved-state handoff.

The midpoint is only 9.825 mm from a historical goal, below the 20 mm exclusion threshold. The training separation checks pass. Admission stops before either policy is queried, and the second segment is blocked. No alternative midpoint, IK or dynamics was evaluated. The geometric half-length does not establish a feasible route.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_pan_midpoint
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_pan_midpoint.py
```
