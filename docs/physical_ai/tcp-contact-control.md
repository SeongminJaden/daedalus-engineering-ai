# Closed-loop normal force at a compliant fixture

This reduced-order experiment reuses the two wall-specific normal effective masses from the passive impact archive, including the AK10 shoulder rotor and 125 g TCP mass at one common posture. Both start at contact with 30 mm/s inward speed and a 1600 N/m unilateral spring. Positive actuator force pushes inward. The fixture exerts −1600 max(x,0) N. Motion obeys m x″ = u − 1600 max(x,0). This local gravity-balanced model assumes ideal normal actuation, exact sensing, fixed geometry, free tangential slip and a rigid tool.

Every millisecond the controller measures force F and normal speed v and commands u = r + 0.5(r − F) − 28v in newtons, saturated at ±3 N. The unguarded control tracks the raw request. The guarded controller limits the reference r to 1.2 N and latches its command to zero if sampled force reaches 1.5 N. The latch cannot remove stored kinetic or spring energy. The midpoint plant takes four steps per control period. Trials last 300 ms. A pass requires peak plant-grid force ≤1.5 N, no trip and force within 0.03 N of the indicated target on every controller sample in the final 50 ms. The report scores the raw request and limited target separately.

| Wall | 0.75 N request, both controllers | 2 N request, direct peak | 2 N request, guarded peak |
|---|---:|---:|---:|
| 3.5 mm | 0.9354 N peak | 2.3620 N | 1.4380 N |
| 4.0 mm | 0.9366 N peak | 2.3640 N | 1.4394 N |

Both walls met the 0.75 N task. Both direct overload runs exceeded the cap. Both guarded runs settled at the reduced 1.2 N target and missed the raw 2 N request. The plant-grid peaks left 0.0620 and 0.0606 N of modeled headroom respectively. A separate high-speed regression demonstrates a latched failure. The test also compares 4 and 8 kHz integration on one overload control and checks actuator work against kinetic plus spring energy.

These results describe scalar contact feedback at one fixed posture. The ideal normal actuator cap, stiffness and controller parameters are illustrative. Installed joint actuation, force-sensor delays, changing arm geometry, continuous peak certification and physical performance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_tcp_contact_control`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_contact_control.py`.
