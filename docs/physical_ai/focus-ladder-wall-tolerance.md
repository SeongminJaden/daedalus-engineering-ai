# Focus-ladder wall sensitivity at fixed archived loads

Predeclare 3.4, 3.5 and 3.6 mm uniform inward walls for the original short arm’s 40 × 80 mm forearm, with an illustrative minimum wall of 3.4 mm. These are modeled deviations of ±0.10 mm; no measured tolerance or supplier guarantee is available. The 125 g TCP load, actual nominal poses, velocities and incoming/outgoing applied commands come from the two archived focus-ladder legs for each drive. Each drive contributed 64 load samples. Reconstruct nominal acceleration algebraically using its original shoulder rotor inertia. The distributed force, couple and distal wrench reconstructed at each sample are frozen. Verify the nominal corner stress and forearm-end displacement against every archived sample before evaluating the same load with each alternate beam section. No controller, IK, integration or torque qualification is repeated. Changes in self-weight and inertia of the alternative gauges are excluded from the frozen loads.

All samples retain the original outer envelope, length and material. At the thin gauge stock material is a subset of the original solid. Thickening by 0.1 mm adds material within at most √2 × 0.1 mm of the original inner boundary. Only one body changes, so subtracting this conservative distance from the original minimum nonadjacent CAD gap yields a lower bound at the same sampled poses. The check additionally measures all ten nonadjacent exact-stock pairs at the terminal pose of each leg for all gauges. Between-tick clearance and unmodeled assemblies remain unassessed.

| Wall | Forearm mass | Peak stress, AK10 / AK80 | Peak deflection, AK10 / AK80 |
|---|---:|---:|---:|
| 3.4 mm | 0.302320 kg | 92.262 / 92.252 kPa | 0.23989 / 0.23986 µm |
| 3.5 mm | 0.310662 kg | 90.024 / 90.015 kPa | 0.23411 / 0.23408 µm |
| 3.6 mm | 0.318973 kg | 87.913 / 87.904 kPa | 0.22865 / 0.22862 µm |

Across the declared gauges both drive histories stay below the 100 kPa and 0.5 µm structural gates, and both exceed 87 kPa even at the thickest gauge. The smallest sampled conservative gap is 49.217 mm. AK80 combined mass ranges from 1.152320 to 1.168973 kg, within the 1.20 kg scenario; AK10 ranges from 1.262320 to 1.278973 kg. The report compares the fixed original and pooled choices without replacing them. A structural pass leaves torque feasibility unknown for a changed drive–arm assembly.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_focus_ladder_wall_tolerance`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_focus_ladder_wall_tolerance.py`.
