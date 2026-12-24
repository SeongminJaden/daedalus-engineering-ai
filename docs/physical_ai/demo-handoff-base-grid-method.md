# Short-arm base width and height search

Evaluate every pairing of 40, 45, 50, 60 and 90 mm outer width with 90, 150 and 171.5625 mm outer height. The width grid exhausts the five distinct blank widths already modeled on the reference arm. Only 90 mm was previously used for the base. The three heights are the existing base-repair controls. The 150 mm blank length, 5 mm wall and episode density of 2700 kg/m³ are fixed. The internal cavity dimensions are outer dimensions minus twice the wall thickness.

Require a positive CAD gap on every nonadjacent pair at all 22 recorded poses on each branch. The archive links 44 occurrences to 25 unique short-arm joint states. At changed widths, rebuild the hollow base, verify all six body transforms, and remeasure all five pairs involving the base. Preserve the other ten exact pair records at every pose. The three 90 mm width controls retain their previous measurements.

| Passing width × height (mm) | Base mass (kg) | Smallest sampled nonadjacent gap (mm) |
|---|---:|---:|
| 90 × 150 | 0.9315 | 0.66237878 |
| 90 × 171.5625 | 1.018828125 | 5.84851301 |

All 12 narrower variants failed; the 90 × 90 control also failed. The least massive qualifying candidate on this finite grid is the previously evaluated 90 × 150 section. Adjacent pairs remain recorded separately, including their intersections. The grid does not establish continuous clearance, a globally lightest section, mounting compatibility or strength.

[Results and pair records](embodiment-demo-handoff-base-grid-v1.json). Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_base_grid`.
