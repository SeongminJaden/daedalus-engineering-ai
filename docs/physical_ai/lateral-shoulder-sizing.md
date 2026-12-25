# Shoulder drive sizing on the saved lateral motion

The adapted short-arm policy issued a command at the first lateral evaluation site. For each saved wall geometry, the evaluator reconstructs its original 125 g plant motion and requires an exact match to the archived reference and trace hashes. It compares two sourced 48 V CubeMars output drives on that motion. The off-axis site has no evaluated motion in this study.

At each of 17 controller ticks the evaluator reads shoulder velocity and evaluates acceleration under each adjoining applied torque, giving 32 one-sided samples across 16 intervals. Forward dynamics uses the corresponding wall geometry and payload. For direct shoulder output, the ideal added torque at a sample is signed shoulder acceleration times rotor inertia times squared reduction ratio. Separate absolute peak torque and speed witnesses are compared with the catalogue nominal output scalars. The two witnesses can occur at different times.

The illustrative 1.30 kg cap covers the forearm stock plus one drive. The evaluator also accepts a different explicit cap or records the mass decision as unknown when it is omitted.

| Drive | Output-reflected rotor inertia (kg·m²) | Estimated peak torque across gauges (N·m) | Gauges meeting all three scalar limits (mm) |
|---|---:|---:|---|
| AK10-9 V2.0 KV60 | 0.0081162 | 3.506–3.649 | 3.4, 3.5, 3.6 |
| AK80-64 KV80 | 0.2312192 | 3.699–3.842 | 3.4, 3.5, 3.6, 3.9, 4.0, 4.1 |

Maximum sampled shoulder speed ranged from 0.130949 to 0.131023 rad/s. Both candidates met both catalogue scalar comparisons at every gauge. The AK10 crosses the mass cap at the three thicker gauges. Mounts, moving drive mass distribution, gearbox losses, coupled torque–speed envelope, thermal duty and installed closed-loop performance remain unassessed. These finite samples support a fixed-motion comparison only.

Generate the sorted JSON report from the repository root with the command below. The 1.30 kg report including the trailing newline has SHA-256 `1b73421e96f8143177896d1b22e9b608f9a75aa36ccf1e9f3001a844411eddc2`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_lateral_shoulder_sizing --mass-cap-kg 1.30
```
