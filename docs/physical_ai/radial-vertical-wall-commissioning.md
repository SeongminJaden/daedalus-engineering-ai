# Commissioned 4 mm short arm on vertical placement 02

The placement archive supplies the folded rest [0, 0, 1.2, 0, −1.4, 0] rad, the selected initial target posture and the six Cartesian subgoals. The new replay validates the 4 mm candidate's 17 original static preparation samples, then moves from the folded rest with zero velocity. It borrows the arch experiment's 64-tick rest-to-target movement and fixed 16-tick hold. These are authored commissioning times. Physical movement gates must pass before the hold. The hold must pass tracking, beam, travel/completion, torque, nonadjacent stock, 0.005 rad joint error and 0.05 rad/s speed checks before the policy can issue a task command.

The achieved handoff supplies q, velocity and reference. Each policy query uses actual FK under the same 125 g model, 32 Hz controller and 256 Hz plant. Subgoals use 40, 40, 48, 56+16, 40 and 40 ticks. The fourth subgoal rechecks the carried and four previously registered IK seeds, chooses the passing 17-sample connection of smallest joint displacement and holds the terminal reference for 16 ticks. Only the tracking deadline is deferred until that hold ends. Other subgoals use the carried seed alone. A failed gate or abstention blocks remaining goals. Preparation adds 2.50 s to the prior reset-based route's clock.

This comparison uses one reused synthetic placement. Holds and adaptive feedback reference actual simulated states; physical commissioning, adjacent-link/fixture clearance, continuous stock clearance on this changed trajectory and hardware limits remain unassessed.

Regenerate with `python -m projects.manipulator.embodiment_radial_vertical_wall_commissioning`.

The movement passed its physical gates at 2.00 s but missed the immediate tracking, joint and speed release limits. TCP error was 1.829637 mm. After the fixed hold, TCP error fell to 0.050458 mm, maximum joint error to 0.000958 rad and peak joint speed to 0.007821 rad/s. The arm released at 2.50 s. The fourth subgoal selected wrist-pitch-minus from the declared roster; all other subgoals used the achieved posture.

| Subgoal | Deadline from folded rest (s) | Terminal error (mm) |
|---|---:|---:|
| 1 | 3.75 | 0.023342 |
| 2 | 5.00 | 0.032452 |
| 3 | 6.50 | 0.034383 |
| 4 | 8.75 | 0.307511 |
| 5 | 10.00 | 0.157810 |
| 6 | 11.25 | 0.154054 |

All six task deadlines passed on the revised clock. Peak applied task torque was 3.761006 N·m and peak sampled task stress was 99602.452 Pa. Minimum sampled nonadjacent stock gap during the task was 0.661655 mm. The prior prescribed-start trajectory's continuous-interpolation certificate does not transfer to these new achieved states. Canonical report SHA-256, including the trailing newline, is `8de9d8934fc7d532d30bd4dd1c592e36bec57a8947b85c34897b883370f5426b`.
