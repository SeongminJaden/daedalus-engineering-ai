# Encoder index-face target

The [registered comparison](embodiment-encoder-index-target-v1.json) fixes one synthetic index-face point at [540, 220, 95] mm before policy inference. The point is offset 20 mm radially and 15 mm axially from the authored fixture center. Both arms and policies pass the historical and training separation gates.

| Arm | Policy | Goal error (mm) | Holding torque (N·m) | Stress (kPa) |
|---|---|---:|---:|---:|
| Short | Regression | 0.838 | 3.904 | 110.650 |
| Short | Radial | 0.032 | 3.907 | 110.774 |
| Nominal | Regression | 0.698 | 4.060 | 116.439 |
| Nominal | Radial | 0.006 | 4.062 | 116.565 |

The radial commands meet the 0.100 mm position gate. All four stationary endpoints exceed the 3.70 N·m and 92 kPa limits. The nominal design also exceeds the mass cap. No movement is authorized. The short arm starts from an achieved loaded release; the nominal arm uses prescribed joint angles and its own forward kinematics. The comparison does not establish contact, optical encoder performance or hardware feasibility.

```sh
python -m projects.manipulator.embodiment_encoder_index_target
python -m pytest -q tests/test_embodiment_encoder_index_target.py
```
