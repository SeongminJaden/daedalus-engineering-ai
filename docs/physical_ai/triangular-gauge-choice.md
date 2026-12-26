# Wall choice on the triangular positioning plate

The source experiment executed three individual datums from the achieved AK10 keyed-plate release on the 3.5 mm wall. Its development-selected rotated fallback used 24 controller ticks. The original and rotated policies issued identical commands at each datum. The gauge comparison uses each execution once and retains the policy decisions, source checks, task seal, command and trace identifiers.

Both candidate arms use the short forearm and 40 × 80 mm outer stock. Rebuilding the 3.5 and 4 mm inward walls updates the forearm section, mass, bending stiffness and inertia. At the 48 incoming/outgoing command samples per datum, forward dynamics on the donor reconstruct acceleration from achieved joint position, velocity and applied torque. Inverse dynamics for each arm then estimates the torque required for those same kinematics, including the 125 g TCP payload and shoulder reflected inertia. The beam response uses the revised mass and section. Every donor sample reproduces archived stress, displacement and signed torque. The sampled stock-gap lower bound subtracts √2 times inward wall growth from the donor minimum to allow for new material near inside corners.

Eligibility requires all three donor task traces, a combined mass at most 1.35 kg, peak required torque at most 4 N·m, stress at most 100 kPa, tip displacement at most 0.5 µm, and positive sampled nonadjacent gap. Two explicit objectives expose the tradeoff.

| Wall | Combined mass | Peak required torque | Peak stress | Peak deflection | Minimum gap lower bound |
|---|---:|---:|---:|---:|---:|
| 3.5 mm | 1.271 kg | 3.492 N·m | 90.456 kPa | 0.245 µm | 48.430 mm |
| 4.0 mm | 1.312 kg | 3.593 N·m | 82.466 kPa | 0.221 µm | 47.723 mm |

Both pass the fixed-motion screen. Minimizing mass selects the thinner wall. Minimizing peak stress selects the thicker wall. Closed-loop tracking, clipping, and the achieved keyed-plate approach for the changed assembly remain unassessed. These simulated load samples reuse the triangular evaluation task. No policy was refitted.

Run `.venv/bin/python -m projects.manipulator.embodiment_triangular_gauge_choice` for canonical JSON and `.venv/bin/python -m pytest -q tests/test_embodiment_triangular_gauge_choice.py` for the focused regression.
