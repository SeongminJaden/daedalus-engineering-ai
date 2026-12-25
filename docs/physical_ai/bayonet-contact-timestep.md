# Coupled contact plant timestep check

One overload trial compares 1 ms with 0.5 ms midpoint integration at a fixed 1 ms controller period. Each controller samples its own achieved state. It computes a new feasible target and held motor torque once per millisecond. The contact reaction is recomputed at each plant stage. Both trials use the identical AK10 achieved hold state, payload, shoulder inertia, controller, spring plane and 300 ms duration. The evaluator requires exact reproduction of the archived 1 ms trace, including commands and force/torque verdicts, before scoring the refinement.

Each trace has 301 controller observations and 300 commands. Maximum position, velocity, force and applied-torque differences use aligned controller ticks. Peak force within each run includes midpoint-stage samples, whose times differ by grid. The terminal force is compared with the last commanded adaptive target since there is no outgoing terminal command. The force tracking gates retain the original 51-sample terminal window, 0.03 N tolerance and 1.5 N measured-force ceiling.

This two-grid sensitivity check cannot bound the continuous solution error or establish an order of convergence. It adds no stock, beam or physical validation. AK80 retains its blocked prerequisite. Generate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_contact_timestep`; verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_contact_timestep.py`.

| Plant rate | Peak sampled force (N) | Terminal force (N) | Final commanded target (N) | Peak applied torque (N·m) |
| --- | ---: | ---: | ---: | ---: |
| 1 kHz | 1.074051709 | 0.976938209 | 0.976981453 | 3.500000 |
| 2 kHz | 1.073991677 | 0.976937998 | 0.976981324 | 3.500000 |

Across matching controller times the largest differences were 0.00055843 N in force, 0.00040724 N·m in applied joint torque, 0.000002173 rad in joint position and 0.00021120 rad/s in joint velocity. Both trials passed the adaptive target and missed both the 2 N request and the 1.2 N force-only ceiling. Neither force trip latched. The shoulder had zero peak torque reserve on both grids.
