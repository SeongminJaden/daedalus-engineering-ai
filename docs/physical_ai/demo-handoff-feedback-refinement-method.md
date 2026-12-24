# Plant-step refinement for the short-arm feedback experiment

Reuse the entire 400 Hz archive. Run eight additional traces: two fixed joint references (historical ungated clone and deterministic teacher), two base-column outer heights (90 and 150 mm), and two finer plant rates (800 and 1600 Hz). The fixed 90 mm computed-torque model samples actual state every 50 ms, using the archived left-knot q, velocity and acceleration. It holds the applied torque over 20, 40, or 80 explicit midpoint steps. The 36/12 gains, ±10 N·m clamp, zero payload, start state, task clock and all targets are unchanged. Each refined trajectory evolves independently; its subsequent commands depend on its new state.

The [archive](embodiment-demo-handoff-feedback-refinement-v1.json) includes every controller-tick state and command, each same-rate difference between bases, and successive same-base grid differences. Compare terminal Cartesian errors in metres and simultaneous applied torques by joint in N·m. These finite-grid differences do not bound the time-continuous error; the original 50 ms joint-reference derivatives and controller discretization are unchanged. No new policy inference, geometric clearance, actual servo record or hardware validation is included.

Reproduce with `python -m projects.manipulator.embodiment_demo_handoff_feedback_refinement`. The generator uses three isolated CPU workers.

| Plant integration rate | Repaired-minus-original terminal task error, clone (µm) | Same difference, teacher (µm) |
|---|---:|---:|
| 400 Hz | +7.96824 | +7.96238 |
| 800 Hz | +7.90633 | +7.90043 |
| 1600 Hz | +7.89056 | +7.88464 |

For either branch, the last refinement changed the paired effect by less than 0.016 µm. Individual terminal errors moved by up to 0.159 µm; the largest change in any sampled task error was 0.992 µm on this last refinement. At 1600 Hz the peak yaw torques (90 → 150 mm) were 0.522177 → 0.515949 N·m for clone and 0.522363 → 0.516132 N·m for teacher. The largest simultaneous per-joint command difference between 800 and 1600 Hz for any unchanged design was below 0.00000461 N·m. All 12 traces completed without torque clipping or travel stops. The shared initial error of 117.493 mm remains the worst recorded task error. Eight new runs took 236.64 s wall time with three workers in the measured environment.
