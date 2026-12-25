# Sampled wall-deviation sensitivity of the lateral policy choice

The short-arm 40 × 80 mm tube retains its exterior and material. The two nominal gauges have predeclared illustrative inward-wall deviations of ±0.10 mm. Each endpoint rebuilds the mass, inertia, beam and stock geometry. Its initial positions, velocities and joint reference are transferred from its nominal wall's commissioned state. After the revised design passes its loaded static start checks, it runs the same frozen adapted lateral command, joint reference and 0.5 s clock with its own plant and controller model. Both nominal results are reused exactly. The off-axis policy input still abstains at every endpoint and has no simulated physical outcome.

| Wall (mm) | Mass (g) | Tracking error (mm) | Peak requested torque (N·m) | Peak stress (kPa) |
|---:|---:|---:|---:|---:|
| 3.4 | 302.320 | 0.690690 | 3.499069 | 91.040299 |
| 3.5 | 310.662 | 0.691618 | 3.519664 | 89.174835 |
| 3.6 | 318.973 | 0.692541 | 3.540182 | 87.416313 |
| 3.9 | 343.716 | 0.695280 | 3.601274 | 82.700365 |
| 4.0 | 351.901 | 0.696180 | 3.621482 | 81.291572 |
| 4.1 | 360.054 | 0.697074 | 3.641611 | 79.954458 |

All sampled runs pass the simulator gates. Requiring 0.36 kg, 1 mm, 100 kPa and 4 N·m across all three sampled thicknesses leaves only the 3.5 mm nominal gauge eligible: the 4.1 mm endpoint exceeds mass by 0.053964 g. A 3.6 N·m scenario also retains only the thinner gauge. At 85 kPa with the same mass cap, neither gauge qualifies. The 3.5 mm band's stress exceeds the cap; the 4 mm band's mass exceeds its cap. The deviations are illustrative and provide no manufacturing distribution. The interval between samples, independent perturbed-arm commissioning, and hardware remain unassessed.

Run `.venv/bin/python -m projects.manipulator.embodiment_lateral_wall_tolerance`. Canonical report SHA-256 including its trailing newline: `5a7954ae74e6f443c7196b5482fe9ae518c12fc10511ee278096d89c16ad417c`.

The [canonical record](embodiment-lateral-wall-tolerance-v1.json) preserves
each transferred start and the simulation traces. Missing execution status
and empty sample sets cannot qualify a design.
