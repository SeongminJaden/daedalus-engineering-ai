# Forearm section choice for arch preparation

The two new rectangular tubes are 40 × 80 × 3.5 and 60 × 60 × 3.5 mm (width, height, wall). Both have the same outer perimeter and material area. Each is lighter than the original 50 × 70 × 4 mm stock at the corresponding length. The illustrative packaging limit allows at most 60 mm width and 80 mm height; no fixture or interface drawing establishes that envelope. A 35 × 85 × 3.5 mm rejection control exceeds it and receives no modeled demand score.

The 4 mm straight-path and 4.5 mm thicker-wall controls retain their source records. Both variants use the original 33 joint postures per arm, a 125 g TCP payload, their own link mass, centroidal inertia, material stiffness and regrown hollow CAD solids. Each pose is screened for joint travel, 4 N·m static holding torque, 100 kPa stress, 0.5 µm displacement and positive gaps on ten nonadjacent pairs. Candidate eligibility requires all checks including the initial rest posture.

Within each arm length, the descriptive frontier minimizes mass and the three peak demands. A separate frontier considers only eligible candidates. The grid is finite. Neither physical manufacture and assembly nor execution of the frozen policy on changed geometry has been validated.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_preparation_sections` and verify with `.venv/bin/python -m pytest -q tests/test_embodiment_arch_preparation_sections.py`.
