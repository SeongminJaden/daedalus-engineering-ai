# Transfer of a 200 g design choice to the third spacer pair

The second spacer pair's 200 g timing-choice archive supplies the design decision under a 3.50 s deadline, 95 kPa peak stress and 4 N·m requested torque. It selects the nominal 4.0 mm arm at 16 ticks per mark. Before opening the third pair's archive, the evaluator independently reproduces that decision and hashes it. It then binds the third pair's previously registered targets, exclusion bank and explicit 200 g payload before emitting a command. The 3.9 mm corrected arm is a fixed comparator. Neither choices nor goals are adjusted using the transfer results.

Both arms use their own archived 200 g releases from folded rest. The evaluator verifies the 64-tick movement, 16-tick hold and actual release state for each design. The goals (453, 174, 27) and (453, 187, 36) mm were previously executed at 150 g. Both new marks use the prior policy and 16 ticks of 32 Hz control with 256 Hz integration. The known mass enters controller, plant and beam calculations. Each query and IK uses achieved joint feedback. The original task gates control continuation; the 95 kPa reserve is scored across the entire episode including commissioning. The 20-tick options have no new execution evidence and would take 3.75 s under this protocol.

| Design at 16 ticks | Third-pair peak stress, 150 / 200 g (kPa) | 200 g peak torque (N·m) | 200 g final error (mm) | 200 g stress headroom (kPa) |
|---|---:|---:|---:|---:|
| Corrected 3.9 mm | 87.923 / 96.040 | 3.917 | 0.415 | −1.040 |
| Selected nominal 4.0 mm | 86.413 / 94.362 | 3.936 | 0.417 | +0.638 |

Both 200 g arms passed the registered task and commissioning gates without clipping. Mark two governed both stress and requested torque. The selected arm passed the separate 95 kPa reserve with 0.064 N·m remaining under the torque limit and zero deadline slack. The corrected arm missed only the stress reserve. The selected arm was also the lightest observed feasible 16-tick option on this transfer.

This tests a previously unexecuted load/goal combination. The goal geometry was already observed at 150 g and the 200 g commissioning traces are shared with the second pair. It is one within-family transfer rather than a new fixture or physical load qualification.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_third_payload`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_third_payload.py`.
