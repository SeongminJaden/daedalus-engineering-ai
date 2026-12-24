# One slower schedule on the original nominal arm

This [timing control](embodiment-detour-nominal-retime-v1.json) keeps the verified [4 mm nominal arm](detour-nominal-retarget.md), retargeted joint endpoints, shaping offsets, policy identity, zero payload, initial conditions, 32/256 Hz clocks, saturation and gains. Only the first-leg reference durations change. Its three rest-to-rest quintic segments span 20, 30 and 50 control periods instead of 16, 24 and 40. At equal path phase, velocity scales by 0.8 and acceleration by 0.64.

The first leg now ends at 3.125 s. The eight-period hold gate runs until 3.375 s; if released, the 20-period second leg ends at 4.000 s. Physical state carries across phase boundaries. The report preserves the original deadline result, evaluates the new trace at the old 2.5 s clock and records the later task verdict separately. No other duration was tested. All executed states are evaluated against ten nonadjacent stock pairs at controller rate; the two shared phase boundaries are retained in both phase records. These samples do not cover swept clearance or physical hardware.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_nominal_retime > /tmp/nominal-retimed-detour.json
cmp /tmp/nominal-retimed-detour.json docs/physical_ai/embodiment-detour-nominal-retime-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_nominal_retime.py
```

## Paired outcome

| Phase | Goal error at new clock | Peak requested torque | Peak root stress | Peak tip displacement |
|---|---:|---:|---:|---:|
| First leg, 3.125 s | 0.90820 mm | 3.677 N·m | 101.489 kPa | 0.41214 µm |
| Hold end, 3.375 s | 0.42730 mm | 2.708 N·m | 79.455 kPa | 0.30878 µm |
| Second goal, 4.000 s | 0.13864 mm | 2.773 N·m | 81.862 kPa | 0.31839 µm |

The first-leg error decreased from 1.320 mm at the original 2.5 s deadline to 0.908 mm at the new 3.125 s deadline. At 2.5 s on the slower trace it was still 68.343 mm. Stress decreased from 109.687 kPa to 101.489 kPa and remained 1.489 kPa above the 100 kPa limit. All hold gate checks passed, no phase clipped a command or stopped, and all sampled gaps were positive (minimum 1.34536 mm). The unchanged 4 mm design still failed the whole-route structural screen.
