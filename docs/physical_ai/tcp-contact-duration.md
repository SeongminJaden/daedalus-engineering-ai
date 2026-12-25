# Shortest sampled duration for a prescribed contact stroke

The fixed candidates are 25, 50 and 100 ms. The arm rotates its shoulder by +0.0015 rad on the same rest-to-rest quintic into the same linear fixture. At each of the 17 common path fractions the evaluator reuses the exact archived posture and external reaction. It scales each velocity by the ratio of the original to revised duration and each acceleration by the squared ratio. It recomputes rigid-arm inverse dynamics, TCP payload gravity/inertia/bias and reflected shoulder rotor torque. Every six-axis signed torque at 100 ms must equal the source row exactly.

The decision requires both walls to stay within joint travel, sampled peak reaction ≤1.5 N and sampled peak absolute shoulder torque ≤18 N·m (AK10 rated output). It picks the shortest tested duration meeting all three criteria. Every candidate passed. Peak force was 1.08128 N at the terminal pose for every duration because configuration and spring law determine the force.

| Duration | 3.5 mm wall peak / time | 4.0 mm wall peak / time |
|---|---:|---:|
| 25 ms | 5.1596 N·m / 4.6875 ms | 5.2958 N·m / 4.6875 ms |
| 50 ms | 3.8727 N·m / 50 ms | 3.9758 N·m / 12.5 ms |
| 100 ms | 3.8727 N·m / 100 ms | 3.9719 N·m / 100 ms |

The 25 ms schedule shifts the peak into the acceleration phase on both walls. There is no observed failing duration or established minimum possible duration. Other actuator ratings, tracking under saturation, thermal duty, continuous peaks and hardware validation remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_tcp_contact_duration`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_contact_duration.py`.
