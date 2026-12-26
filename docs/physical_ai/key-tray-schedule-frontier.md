# Key-tray wall and schedule frontier

The [paired evaluator](embodiment-key-tray-schedule-frontier-v1.json)
combines the 4.0 and 4.1 mm walls at 16 and 20 ticks per mark. Each
comparison binds the design, policy, task, commissioning release and trace
hashes. It retains the blocked second mark for 4.0 mm at 16 ticks as unknown.

At the original 3.50 s deadline, only 4.1 mm at 16 ticks completes the
full route under the registered limits. At 3.75 s, 4.0 mm at 20 ticks,
4.1 mm at 16 ticks and 4.1 mm at 20 ticks are nondominated across duration,
mass, requested torque and stress. A 3.95 N·m torque cap selects 4.0 mm
at 20 ticks. A 93 kPa stress cap selects 4.1 mm at 20 ticks. Applying both
caps leaves no feasible observed option.

This is retrospective selection on one reused synthetic fixture. The longer
schedule is an exploratory deadline change. No physical performance or
unobserved option is inferred.

Report SHA-256 `ac261c2612f120d73de206e8a4c3eaeaa9cb876eda209890fb41abd6fca33e34`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_schedule_frontier
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_schedule_frontier.py
```
