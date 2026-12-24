# Two policy-controlled waypoints with achieved-state feedback

The short and nominal arms share an ordered synthetic task. From the registered new joint seed (0.02, −0.48, 0.98, 0, −0.50, 0.01) rad at rest, the arm must reach (501, 153, 3) mm by 0.625 s, then (492, 158, 6) mm by 1.250 s. Goal coordinates were fixed before inference and checked against the original and additional fitting goals and previous evaluation goals. The separate [design-specific adapters](design-support-expansion.md) and their hulls remain frozen. This is an authored evaluation task with one starting posture.

At each reached decision point the policy observes the current FK of the simulated plant and the next Cartesian goal. An admitted command goes through deterministic position IK seeded from those same joints. The joint controller follows a 625 ms quintic at 32 Hz with gains 36/12 and a ±4 N·m clamp; the matched rigid plant advances at 256 Hz using explicit midpoint steps. At a successful first deadline, measured joint position **and velocity** carry into the second leg. Its reference starts at that position with zero desired velocity; feedback sees any actual residual velocity. Local trace timestamps are offset by the row's route start time. Left and right boundary loads at a handoff belong to the previous and next commands respectively.

Each waypoint must meet the 1 mm tracking tolerance and both sampled structural limits (100 kPa root stress and 0.5 µm transverse forearm-tip displacement). A missed waypoint, numerical or joint-travel stop, unresolved IK, or gate abstention blocks the suffix before any further policy request. There is no teacher fallback, assumed arrival or waypoint teleportation. The waypoint-level policy and joint servo operate at different clocks. The finite beam samples omit between-update peaks and vibration. No collision, real actuator or hardware reliability conclusions follow.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_policy_task /tmp/daedalus-design-support-expansion.json > /tmp/daedalus-sequential-policy-task.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_policy_task.py
```

## Results

| Arm | Waypoint | Status | Deadline error (mm) | Clipped updates / 20 | Peak stress (kPa) | Peak tip displacement (µm) |
|---|---:|---|---:|---:|---:|---:|
| short | 1 | abstained | — | — | — | — |
| short | 2 | blocked_by_prior_waypoint | — | — | — | — |
| nominal | 1 | abstained | — | — | — | — |
| nominal | 2 | blocked_by_prior_waypoint | — | — | — | — |

Input SHA-256 `2a8726885979aa496b86b719d096fca6e5a0add2a398afd40817c2b895809975`. Report SHA-256 `2a5ef9b824af3b4daaca97bf7762881658c05ba73d799457be2cb2bbb33f8405`.

Neither arm issued the first command. The maximum signed training-hull facet distance was +1.610 mm for the short arm and +1.961 mm for the nominal arm. Both second-waypoint requests were therefore suppressed. No controller updates occurred, so deadline error, torque clipping and beam demand are unassessed for this route. The task and gates were retained as declared. The achieved-state handoff and stop behavior are exercised in regression fixtures rather than presented as observed route performance.

A separate software positive control injects a test-only command oracle on two
nearby FK goals. It exercises both real simulated legs and checks the achieved
position and nonzero velocity handoff. It is excluded from the reported frozen
policy task results and supplies no learned-policy success evidence.
