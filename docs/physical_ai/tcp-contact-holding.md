# Joint holding torque under the delayed contact governor

This screen asks what actuator torques would hold the arm fixed against the observed reaction. It rebuilds each 3.5 or 4.0 mm wall arm at the joint posture pinned by the passive contact archive. With the 125 g TCP payload, all links carry their source weight using the registered 2700 kg/m³ density. The fixture reaction is −F times the inward unit normal in the world frame, through the TCP with no applied couple. The actuator holding vector is the gravity and payload holding vector plus F times the normal Jacobian row. The ideal reflected rotor contributes no static torque at rest.

The signed torque is affine in F. Its absolute maximum on the archived sampled range for each joint occurs at either zero force (initial touch) or the peak sampled force. The report retains both signed endpoints, the governing contact force per joint, the parent trace digest and the original raw, governed, trip and cap verdicts. It covers 36 governor conditions and 12 unguarded controls. It does not substitute commanded force for the achieved reaction.

| AK10 shoulder demand | 3.5 mm wall | 4.0 mm wall |
|---|---:|---:|
| Payload and arm gravity, no contact | 3.387 N·m | 3.486 N·m |
| Selected 1.05 N ceiling, 5 ms overload | 3.995 N·m | 4.094 N·m |
| Worst across all governor settings | 4.075 N·m | 4.175 N·m |
| Worst unguarded overload | 4.515 N·m | 4.615 N·m |

All shoulder values are below the catalog's 18 N·m rated output scalar (48 N·m peak, 48 V AK10-9 V2.0 KV60). No gearing conversion was applied. Failed contact tasks retain their failures even where static torque is below rated. Other joint ratings and continuous holding duty are unavailable. The scope excludes dynamic acceleration torque, servo compensation, thermal conditions, actuator mass beyond the registered arm model and hardware qualification. A finite-difference gradient of external and gravitational potential independently checks all six signed holding torques.

Regenerate using `.venv/bin/python -m projects.manipulator.embodiment_tcp_contact_holding`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_contact_holding.py`.
