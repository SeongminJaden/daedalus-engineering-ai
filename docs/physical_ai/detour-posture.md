# Static posture adjustment at the short arm’s worst gravity-stress pose

The [diagnostic](embodiment-detour-posture-v1.json) evaluates gravity at all 149 distinct achieved controller poses of the [short-arm 125 g replay](embodiment-detour-short-loaded-v1.json). It selects the highest forearm root stress, taking the earliest tick on a tie. The position target is the achieved TCP location at that tick. Orientation is free. The same 4.5 mm short arm, 90 × 150 mm base and known TCP point mass are used throughout.

The objective is the largest of three dimensionless ratios: maximum absolute holding torque over 4 N·m, root stress over 100 kPa, and tip displacement over 0.5 µm. At most eight local descent iterations are allowed. A central difference with a 0.00001 radian increment estimates the objective gradient. Its component in the null space of the translational Jacobian gives a trial direction. Trial lengths are 0.16, 0.08 and 0.04 rad. At most eight least-squares corrections restore the TCP position to within 10 nm. A projected posture must respect joint limits, improve the objective and have positive CAD separation on all ten nonadjacent stock pairs to be accepted. The archive retains the original posture, each attempted step, the achieved FK, static demands and CAD results for projected trials.

The objective uses illustrative thresholds. The adjustment is offline and local to one saved posture. It provides no transition path, timing, orientation constraint, adjacent-part check or hardware evidence.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_posture > /tmp/detour-posture.json
cmp /tmp/detour-posture.json docs/physical_ai/embodiment-detour-posture-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_posture.py
```

The worst gravity-stress pose was tick 17 (0.53125 s). It already passed the three static limits. One accepted adjustment lowered the largest demand-to-limit ratio from 0.980924 to 0.975985; stress governed initially and holding torque governed afterward. Root stress fell from 98.092 to 97.509 kPa and tip displacement from 0.32449 to 0.32094 µm, while holding torque rose from 3.85128 to 3.90394 N·m. Position changed by 2.83 nm and minimum sampled stock separation increased from 18.521 to 26.433 mm. The next three projected trials gave no admissible decrease. This small tradeoff leaves the earlier whole-route failure unresolved.
