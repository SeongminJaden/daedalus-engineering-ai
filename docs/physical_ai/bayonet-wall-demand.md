# Matched-motion wall choice under contact

Two existing short-arm hollow forearms share a 40 × 80 mm outer envelope and differ in inward wall thickness, 3.5 or 4 mm. The experiment rebuilds each registered assembly. The comparison fixes the achieved thin-arm contact poses, velocities, accelerations and signed TCP reactions for all 600 incoming/outgoing load cases. A wall is eligible only if its peak required joint torque, corner stress, transverse forearm-end displacement and five sampled CAD checks all meet the original limits.

The inverse-dynamics calculation includes revised rigid masses and inertias, the fixed TCP point payload, the same shoulder rotor, and the signed contact reaction. The motor must supply inverse-dynamics torque less the external reaction's generalized torque. Beam calculations use the matching revised section, self-weight/inertia, distal loads and signed TCP reaction. The baseline must reproduce the archived stresses and deflections and reconstruct all six applied torques to within 1e−8 N·m. Baseline verdicts use the archived applied torques to avoid classifying roundoff as a cap exceedance.

These are prescribed-motion demands on a reused overload. A different assembly would have its own commissioned state, feedback response and force history. Contact force tracking, structural fatigue and material allowables for the changed assembly remain unassessed. Stock evidence covers ten nonadjacent pairs at five recorded times.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_wall_demand`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_wall_demand.py`.

| Wall (mm) | Forearm mass (kg) | Peak root stress (kPa) | Peak end displacement (µm) | Peak required joint torque (N·m) | Failed gate |
|---:|---:|---:|---:|---:|---|
| 3.5 | 0.310662 | 106.325 | 0.301911 | 3.500000 | Stress |
| 4.0 | 0.351901 | 96.464 | 0.272232 | 3.583857 | Torque |

The 4 mm wall reduces peak stress below the 100 kPa screen, adds 41.24 g and requires 0.08386 N·m above the 3.50 N·m cap on this motion. Both designs pass the 0.5 µm displacement and sampled stock checks. Neither is eligible.
