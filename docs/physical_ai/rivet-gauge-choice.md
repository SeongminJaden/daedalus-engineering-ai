# Forearm wall choice under a fixed mass budget

The design question is whether the next half-millimetre inward gauge can address the observed rivet stress failure within a 0.360 kg forearm budget. The grid is 3.5, 4.0 and 4.5 mm at the same 40 × 80 mm outer section, 145.462 mm length and modeled AlSi10Mg material. A pinned earlier short-arm beam study supplies a 4.5 mm wall precedent on a different outer section. The dimensions describe candidate blanks. Supplier availability, corner radii, dimensional tolerances and manufacturing process qualification remain unverified.

Rebuild each arm and compute its mass before considering task outcomes. At fixed material density (2700 kg/m³), rectangular hollow-section area gives a mass-only ceiling of 4.099337 mm. The 4.5 mm section weighs 0.392353 kg, exceeding the budget by 32.353 g. Its task response is unassessed. This bound is independent of stress and applies only to this outer geometry and length.

The selection function receives only development rows, rebuilt properties and identities. It requires both latch and clip to pass their physical and 87 kPa task stress gates, then selects the lowest-mass passing candidate. Both tasks used 125 g and the sealed 36/12 then 64/16 controller gains. The 3.5 mm arm (0.310662 kg) reached peak stresses of 93.619 and 92.939 kPa, respectively. The 4.0 mm arm (0.351901 kg) reached 85.350 and 84.744 kPa. Only 4.0 mm qualified.

After sealing that choice, the evaluator reads its previously recorded, independently commissioned 150 g rivet run. It passed both mark deadlines and the original physical gates, but exceeded the design stress limit by 2.914 kPa. No tested gauge therefore satisfies the combined development and rivet requirements. Rivet motivated the question and is a reused synthetic stress test. Independent validation and physical performance remain unassessed. A new rollout was unnecessary because the only new candidate exceeded the mass cap.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_rivet_gauge_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_rivet_gauge_choice.py`.
