# One inward wall increase on the retargeted nominal arm

The registered [stress-failure assembly](detour-nominal-retarget.md) has a **4.0 mm wall** on a 50 × 70 mm forearm. This single variant increases the wall inward to **4.5 mm**, keeping the length, outer section, base, frames and initial dynamic state fixed. The original and candidate complete assembly hashes and centre-of-mass inertia tensors are included in the [archive](embodiment-detour-nominal-thick-wall-v1.json). The stock density is 2700 kg/m³.

The new assembly supplies feedback inverse dynamics, rigid plant inertia, cross-sectional beam properties and stock solids. The evaluator copies the existing nominal-specific IK references and compares every controller-tick reference and clock with its baseline. The 2.5 s first leg precedes the same eight-period hold and original release gate. The second leg has a 3.375 s deadline if released. All executed controller states receive ten nonadjacent hollow-stock CAD checks; shared phase boundaries appear in adjacent records. The sampled checks do not cover swept motion, contact, physical interfaces or hardware suitability. There was no optimization, policy fitting, IK adjustment or change in timing.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_nominal_thick_wall > /tmp/thick-nominal-detour.json
cmp /tmp/thick-nominal-detour.json docs/physical_ai/embodiment-detour-nominal-thick-wall-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_nominal_thick_wall.py
```

## Results

| First-leg metric | 4.0 mm control | 4.5 mm variant |
|---|---:|---:|
| Forearm mass | 400.285 g | 446.299 g |
| Peak modeled root stress | 109.687 kPa | 102.056 kPa |
| Peak modeled tip displacement | 0.44682 µm | 0.41314 µm |
| Peak requested torque | 3.892 N·m | 4.020 N·m |
| Clipped control commands | 0 / 80 | 2 / 80 |
| First-goal error at 2.5 s | 1.320 mm | 1.325 mm |

The added wall costs 46.015 g. Its local centre-of-mass inertia increases along x, y and z by 0.000040685, 0.000119473 and 0.000131174 kg·m². Peak stress decreased by 7.631 kPa but remained 2.056 kPa above the 100 kPa limit. First-leg torque also reached the clamp, so this candidate failed the whole-route screen. It passed all subsequent hold release checks (0.662 mm error at release) and reached the second goal with 0.133 mm error. Peak hold and second-leg stresses were 74.270 and 76.385 kPa; neither phase clipped. The minimum sampled nonadjacent stock gap was 2.51825 mm.
