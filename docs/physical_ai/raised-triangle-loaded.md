# Loaded transfer of the 16-tick raised-fixture route

The single changed condition is a known 150 g TCP point mass, compared with the archived 125 g route. Both short-arm assemblies retain their individual forearm mass, inertia and 3.5 or 4 mm section. The 150 g source contains separate 64-tick folded-rest commissioning and 16-tick hold traces for each arm. The evaluator checks the initial rest state, loaded first torque request, hold handoff, phase gates and achieved release. Only commissioning phases are reused from that source. The two keyed approach marks run freshly at 24 ticks each, followed by triangular marks 1, 3 and 2 at 16 ticks each. Every phase carries position, velocity and controller reference forward.

The same TCP point mass enters controller inverse dynamics, plant acceleration and sampled beam loads. Control remains at 32 Hz, the midpoint plant at 256 Hz, the shoulder rotor and gains unchanged. The approach uses its original frozen policy; the triangular route uses its sealed rotated fallback. Requests use achieved TCP and retain the respective training and diagnostic exclusions. The actuator cap is 4 N·m; tracking, stress and displacement limits are 1 mm, 100 kPa and 0.5 µm. Positive sampled nonadjacent stock gaps and absence of clipping are required.

| Wall | Payload | Peak route torque | Peak route stress | Final mark error |
|---|---:|---:|---:|---:|
| 3.5 mm | 125 g | 3.616 N·m | 93.929 kPa | 0.953 mm |
| 3.5 mm | 150 g | 3.736 N·m | 98.588 kPa | 0.950 mm |
| 4.0 mm | 125 g | 3.720 N·m | 85.624 kPa | 0.959 mm |
| 4.0 mm | 150 g | 3.840 N·m | 89.793 kPa | 0.955 mm |

Both loaded arms passed both keyed approach marks and all three triangular marks without clipping. On this route the thinner wall has 1.412 kPa of modeled stress margin and the thicker wall has 0.160 N·m of modeled torque margin. These specific simulated trajectories reuse development goals. The comparison does not measure payload capacity, hardware ratings or continuous clearance.

Run `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_loaded` to regenerate. Run `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_loaded.py` for byte reproduction, handoff verification and independent reconstruction of the loaded controller request and first eight plant substeps.
