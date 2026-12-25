# Equal-mass forearm section selection

Three nominal hollow sections use a constant 4 mm wall, 120 mm sum of outer width and height, 896 mm² of material area, 145.462 mm length and 2700 kg/m³ modeled density. The design allowance is 60 mm wide by 80 mm high. Each uses a uniform, square-cornered inward wall, positive bore and an unchanged straight extrusion. These are modeled manufacturing constraints. Stock availability, corner radii, tolerances and mounting interfaces remain unverified.

Rebuild each forearm on the same short-arm assembly. For each of the latch and clip development tasks, use the achieved 4 mm baseline start, first mark and second mark. The six joint configurations are common to all candidates. At each configuration apply gravity to the arm and 125 g TCP point mass with zero velocity and acceleration. Retain six signed holding torques, beam response, joint travel and ten nonadjacent CAD stock pairs. Require forearm mass ≤0.360 kg, peak absolute holding torque ≤4 N·m, root stress ≤87 kPa, tip displacement ≤0.5 µm, allowed travel and positive nonadjacent gaps. Select the eligible section with least peak stress; break ties by section identifier.

| Outer width × height | Peak stationary stress | Minimum sampled nonadjacent gap | Eligible |
|---|---:|---:|---|
| 40 × 80 mm | 80.284 kPa | 47.969 mm | Yes |
| 50 × 70 mm | 83.594 kPa | 48.986 mm | Yes |
| 60 × 60 mm | 89.963 kPa | 49.658 mm | No |

All three masses are 0.351901 kg and peak holding torque is 3.537436 N·m. Widening the section changes directional stiffness and improved the observed minimum stock gap, but raised worst stress on these postures. The square section exceeded the stress budget at the second latch mark and the first clip mark.

The selected 40 × 80 × 4 mm geometry and policy match the archived 150 g independently commissioned rivet experiment. Both marks passed its original execution gates, but the 89.914 kPa route peak exceeded the design budget. The other sections have stationary results only. Rivet is a reused stress test, and the sampled results establish neither continuous clearance nor hardware performance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_rivet_aspect_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_rivet_aspect_choice.py`.
