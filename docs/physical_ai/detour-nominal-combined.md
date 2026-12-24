# Combining the thicker nominal forearm with the slower first leg

The [candidate](embodiment-detour-nominal-combined-v1.json) combines the [4.5 mm inward wall](detour-nominal-thick-wall.md) with the [20/30/50-period first-leg schedule](detour-nominal-retime.md). Both archived controls share the original nominal retarget's goals and reference knots. The comparison pins their design, policy, timing and reference identities, reuses their saved outcomes, and runs one new candidate. Nominal joint frames and the 50 × 70 mm outer section remain fixed; the thicker forearm weighs 446.299 g versus 400.285 g for the 4 mm parent. The candidate uses its own mass, inertia, beam section and hollow-stock solids.

The first checkpoint is at 3.125 s. The eight-tick hold can release the second leg at 3.375 s; the final checkpoint is at 4.000 s. The archive also saves first-goal error at the original 2.5 s deadline. Each phase uses the same 32 Hz controller, 256 Hz rigid plant, ±4 N·m cap, 100 kPa stress limit, 0.5 µm displacement limit and 1 mm tracking criterion as the previous studies. It retains ten nonadjacent CAD pairs at each controller state and all failed controls. This is a reused simulated task; sampled clearance and equivalent-static beam checks do not validate continuous motion, real hardware or material strength.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_nominal_combined > /tmp/nominal-combined-detour.json
cmp /tmp/nominal-combined-detour.json docs/physical_ai/embodiment-detour-nominal-combined-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_nominal_combined.py
```

## Paired outcomes

| Forearm wall | First-leg deadline | First error | Peak first-leg stress | First-leg clipped commands | Whole-route result |
|---|---:|---:|---:|---:|---|
| 4.0 mm | 3.125 s | 0.908 mm | 101.489 kPa | 0 | Failed stress |
| 4.5 mm | 2.500 s | 1.325 mm | 102.056 kPa | 2 | Failed stress and clipping |
| 4.5 mm | 3.125 s | 0.912 mm | 94.566 kPa | 0 | Passed revised schedule |

The combined candidate was 68.339 mm from its first goal at the old 2.5 s deadline. Under the revised clock, tracking error was 0.428 mm at hold release and 0.140 mm at the final goal. Stage peak stresses were 94.566, 74.149 and 76.386 kPa; tip displacements were 0.38112, 0.28564 and 0.29453 µm, respectively. Peak requested torque was 3.797 N·m, with no clipping or travel stop. The 129 distinct controller poses all had positive nonadjacent gaps; the sampled minimum was 1.34590 mm.
