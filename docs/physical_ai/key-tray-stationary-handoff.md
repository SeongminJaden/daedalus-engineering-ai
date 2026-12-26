# Key-tray post-task handoff

The [hold replay](embodiment-key-tray-stationary-handoff-v1.json) starts
from each wall’s achieved 20-tick key-tray endpoint at 3.75 s. It keeps the
final reference for eight controller ticks, ending at 4.00 s with 200 g
payload. Both walls pass the sampled tracking, speed, joint, stress, torque
and stock checks with no clipped commands.

For 4.0 and 4.1 mm respectively, peak hold stress is 89.867 and 88.350 kPa,
peak requested torque is 3.8330 and 3.8526 N·m, and maximum sampled joint
speed is 0.008821 and 0.008825 rad/s. Each result includes the achieved
state, trace hash and limiting tick. This is a reused synthetic fixture.
The hold does not establish a physical stop or continuous-time clearance.

Report SHA-256 `e938bee43af708031305a876b3652f1528235680e12ac9e4666283024764cb71`.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_key_tray_stationary_handoff
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_key_tray_stationary_handoff.py
```
