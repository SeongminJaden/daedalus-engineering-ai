# Nominal-arm Cartesian retargeting of the fixed detour

This single candidate solves the two archived donor Cartesian commands on the nominal arm in order. The original starting joint pose seeds the first deterministic position IK solve, and its solution seeds the second. Cartesian tracking is scored against the unchanged absolute goals. The frozen donor issued no additional requests. The [comparison](detour-morphology-transfer.md) previously copied the donor joint endpoints directly.

For each intermediate planning knot, subtract the donor's direct joint interpolation at that path fraction (3/16 or 1/2), then add the same joint-angle difference to the nominal direct interpolation between its own endpoints. This preserves the donor planner's relative offsets at two homologous joint configurations, but does not preserve Cartesian clearance. The choice was fixed before simulation; there is no search for a better nominal detour. Both reference endpoints and every shaping knot must satisfy nominal joint travel limits.

The [archive](embodiment-detour-nominal-retarget-v1.json) retains both IK results, phase-specific task, torque and beam metrics, and ten exact nonadjacent stock-pair checks per executed controller state. The first leg uses 16, 24 and 40 controller periods; the eight-period hold must pass its original release gate before the 20-period final leg. Actual joint position and velocity carry across every phase. The nominal controller and rigid plant use the same 32/256 Hz clocks, ±4 N·m clamp and zero payload as both controls. Whole-route eligibility additionally requires sampled clearance at all executed phases and passing structural screens. CAD is evaluated after each simulated phase without applying contact forces. Measurements between ticks and physical suitability are outside scope.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_nominal_retarget > /tmp/nominal-retarget.json
cmp /tmp/nominal-retarget.json docs/physical_ai/embodiment-detour-nominal-retarget-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_nominal_retarget.py
```

## Observed outcomes

Both nominal IK solves converged. Under the same release protocol, retargeting reduced hold-end error from 19.449 mm to 0.661 mm, enabling the original second goal to be reached at 3.375 s. The first-leg stress peak remained above its scenario limit, so the candidate failed the whole-route screen.

| Nominal retargeted phase | Goal error (mm) | Peak request (N·m) | Peak root stress (kPa) | Peak tip displacement (µm) |
|---|---:|---:|---:|---:|
| First leg, 2.500 s | 1.320 | 3.892 | 109.687 | 0.447 |
| Hold end, 2.750 s | 0.661 | 2.710 | 79.589 | 0.309 |
| Second goal, 3.375 s | 0.132 | 2.773 | 81.861 | 0.318 |

The nominal copy control had reached 109.248 kPa in its first leg, versus 96.871 kPa for the original short arm; the limit was 100 kPa. Neither retargeted nominal nor short arm met 1 mm at the original 2.5 s checkpoint. The release rule instead checks tracking at 2.75 s. All executed retargeted intervals respected the ±4 N·m clamp without clipping, and all ten nonadjacent stock pairs had positive gaps at 109 distinct controller states. Two shared phase-boundary states are retained in both adjacent phase records.
