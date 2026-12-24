# Sustained teacher handoff on inspection-stair

At the first positive-time authored waypoint (0.35 s), replace the frozen clone's command with a gain-one Cartesian teacher and deterministic position IK. Both branches begin with the same joints at 0.30 s. The teacher carries its achieved joints through 21 updates, including the next two authored waypoints. The archived clone continuation supplies the paired control. Both share the interpolated targets, 50 ms clock, 1 rad/s joint-speed cap and 5 mm goal tolerance. The trapezoidal error integral covers 0.30–1.35 s. Each interval measures the distance between achieved TCP position and the scheduled goal.

| Forearm | Clone → teacher error integral (mm·s) | Clone → teacher terminal error (mm) | Speed-clipped updates in each branch |
|---|---:|---:|---:|
| Short | 31.177 → 31.164 | 4.909 → 4.898 | 7 |
| Nominal | 85.201 → 85.111 | 4.909 → 4.897 | 12 |
| Long | 98.074 → 97.986 | 2.462 → 2.450 | 13 |

The teacher slightly reduced integrated tracking error at each length. The short arm retained the lowest integrated error; the long arm retained the lowest terminal error. The 63 archived clone continuation commands include 62 outside its training displacement hull. A deployment gate would abstain there. The comparison uses one synthetic development family and assumes perfect kinematic state feedback. The archive records static holding demand only. It supplies no evidence on held-out tasks, acceleration-limited dynamics or actuators.

[Paired results](embodiment-demo-teacher-handoff-v1.json). Reproduce with `python -m projects.manipulator.embodiment_demo_teacher_handoff`.
