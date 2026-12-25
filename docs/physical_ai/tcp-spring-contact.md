# Passive TCP impact on a compliant fixture

This synthetic design experiment places a flat, massless fixture through the TCP at the archived AK10 3.5 mm wall commissioning posture. Both arms take the same six joint angles. Gravity is assumed balanced and the actuators supply no incremental torque during contact. The incident velocity is prescribed separately from the archived commissioning velocity. The fixture resists inward displacement along base +Y with linear stiffness 1600 N/m. Tangential slip is free. The probe starts at initial touch at 30 mm/s normal speed. The illustrative peak reaction limit is 1.5 N. These scenario parameters were fixed before evaluating either arm.

The model rebuilds each hollow section and its mass properties. It adds the 125 g TCP point mass and AK10 output-side rotor inertia at the shoulder to the source arm mass matrix. With normal Jacobian row j, the locally free joint system has effective normal mass m = 1/(j M⁻¹ jᵀ). Initial joint velocity is M⁻¹ jᵀ m v, the minimum-energy velocity yielding the prescribed normal speed. Tangential velocity may be present. M and the Jacobian are held fixed through contact.

The signed reaction on the arm is −k x during compression and rebound. The spring returns to zero compression and separates after π√(m/k) seconds. The archived 17 samples include peak compression. The analytic peak force v√(km) is compared with the inclusive cap, and its inverse gives the limiting approach speed. Crossing the cap flags the episode. There is no force-clamping action. No adhesion, damping, friction, tool bending, Hertz contact stress, controller impedance or rebound recontact is modeled.

| Forearm wall | Effective mass | Peak force | Peak penetration | Limit-equivalent speed |
|---|---:|---:|---:|---:|
| 3.5 mm | 0.34681 kg | 0.70669 N | 0.44168 mm | 63.68 mm/s |
| 4.0 mm | 0.34833 kg | 0.70824 N | 0.44265 mm | 63.54 mm/s |

Both reactions fall below the synthetic cap. The 4 mm wall increases peak force by 0.00155 N in this posture. Absolute force depends on the assumed stiffness, incident speed and free-joint boundary. This is a local analytical contact episode, with closed-loop tracking, changing geometry during impact and hardware performance unassessed.

Regenerate using `.venv/bin/python -m projects.manipulator.embodiment_tcp_spring_contact`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_spring_contact.py`.
