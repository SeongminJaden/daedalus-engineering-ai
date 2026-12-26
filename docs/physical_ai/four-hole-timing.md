# Two timing protocols for four-hole positioning

The original 16-tick evaluation exposed a 1.050014 mm miss at the clip-seat approach's positive-X, negative-Y corner. This follow-up uses that fixture as retrospective development. Exactly one alternative, 24 ticks per mark, was declared before replay. All four corners and both origins remain in each policy's denominator. A duration is selected for development only if every required case passes, including coverage.

Every issued command and position IK endpoint comes from the pinned earlier archive. The evaluator verifies each original trace and the actual position, velocity and controller reference at each approach release. Identical commands from the frozen and adapted modes share one movement. Abstentions retain no command or run at either duration. The alternative scales the original quintic's time derivatives, retains the 32 Hz controller, 256 Hz plant, gains, payload and unchanged physical gates, and records the TCP error at the original and revised deadlines. A pass at 0.75 s is assessed against a deadline 0.25 s later than the original.

This comparison supplies no independent validation of the selected schedule. A fresh predeclared fixture or approach group is needed for that purpose. Contact, hardware and continuous clearance are unassessed.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_four_hole_timing`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_four_hole_timing.py`.

| Policy | 16 ticks (0.50 s) | 24 ticks (0.75 s) | Development choice |
|---|---|---|---|
| Frozen cascade | 6 pass, 2 abstain | 6 pass, 2 abstain | None |
| Rotated fallback | 7 pass, 1 tracking failure | 8 pass | 24 ticks |

At the previously failed corner, the longer movement was 4.672292 mm from the target at the original deadline and 0.593886 mm away at its revised deadline. Across all eight longer movements the worst terminal error was 0.636544 mm, peak requested torque was 3.525830 N·m and peak modeled stress was 91.4779 kPa. These are development outcomes on the same targets that motivated the timing change.

Each retimed movement is scored against every gate named in its original positioning trace. The phase evaluator additionally reports commissioning endpoint joint-error and speed checks, which the positioning controls do not register. All eight retimed movements passed both additional diagnostics as well.
