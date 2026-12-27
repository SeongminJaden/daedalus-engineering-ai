# Signed torque attribution for the selected AK70 design

The 3.5 mm forearm with AK70 drive is the only observed design passing both
synthetic tasks at the 3.700 N·m cap. This study reconstructs the saved ideal
controller requests from signed model terms without integrating new motion.

| Task | Peak shoulder request (N·m) | Arm gravity | Payload gravity | Remaining signed terms | Margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| Encoder | 3.698837 | 3.156897 | 0.537303 | 0.004638 | 0.001163 |
| Drain | 3.342279 | 2.900402 | 0.441847 | 0.000030 | 0.357721 |

The encoder peak occurs at tick 58 (1.8125 s). Gravity accounts for most of
the signed peak. This decomposition does not establish the effect of changing
mass, geometry or control gains. Remaining terms include velocity, reference
acceleration, feedback and shoulder rotor contributions. All 768 signed scalar
requests reconstruct within 1e-10 N·m. Contact, friction measurements, thermal
limits and hardware torque remain unverified.

[Machine-readable evidence](embodiment-ak70-task-torque-terms-v1.json) binds the
input reports by SHA-256. Reproduce with

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_task_torque_terms > /tmp/torque.json
cmp /tmp/torque.json docs/physical_ai/embodiment-ak70-task-torque-terms-v1.json
```
