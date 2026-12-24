# Can another nominal-arm posture hold the worst loaded TCP position?

The [stationary diagnostic](embodiment-detour-loaded-gravity-v1.json) supplies 149 achieved poses from the [nominal 125 g detour](embodiment-detour-loaded-retime-v1.json). For each pose the [search](embodiment-nominal-loaded-posture-v1.json) takes the largest of three ratios: absolute peak joint holding torque over 4 N·m, root stress over 100 kPa and forearm-tip displacement over 0.5 µm. It selects the highest ratio across the route, using the earliest tick on a tie, and checks that the saved pose actually exceeds a limit. The goal is that pose’s achieved TCP position; orientation is free.

The search follows the [short-arm procedure](detour-posture.md) with a maximum of eight iterations and three trial lengths (0.16, 0.08 and 0.04 rad) per iteration. A 0.00001 rad central difference estimates the objective gradient. Its projection onto the translation Jacobian's null space generates trials. Up to eight joint corrections restore the desired TCP position to within 10 nm. Only a joint-limited, position-matched trial with ten positive nonadjacent stock gaps and a strictly smaller objective can replace the current posture. Failed trials remain in the archive. The arm holds the known 125 g at its TCP with zero velocity and acceleration. The results apply to an isolated position with illustrative limits and provide no execution path or hardware qualification.

```sh
.venv/bin/python -m projects.manipulator.embodiment_nominal_loaded_posture > /tmp/nominal-loaded-posture.json
cmp /tmp/nominal-loaded-posture.json docs/physical_ai/embodiment-nominal-loaded-posture-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_nominal_loaded_posture.py
```

Tick 34 (1.0625 s) had the highest ratio, 1.084649. Eight accepted changes among 12 trials reduced it to 1.030678 at the iteration cap. Root stress fell from 108.465 to 103.068 kPa and tip displacement from 0.45405 to 0.42296 µm. Maximum joint holding torque rose from 3.72515 to 4.10763 N·m, crossing the torque cap. The minimum nonadjacent gap increased from 15.000 to 27.849 mm and the final TCP error was below 0.000001 mm. None of the 12 tested postures met every limit; feasibility elsewhere remains unresolved.
