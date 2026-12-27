# Label-roll retiming under physical reserves

The [retiming study](embodiment-frame-label-roll-retime-v1.json) compares the archived 32-tick failure with one new 48-tick simulation. The short arm, commissioning release, payload, policy command, IK target, controller gains and physical limits remain fixed.

At 1.50 s the movement passes all nine modeled gates. Final error is 0.688 mm, peak requested torque 3.614 N·m, peak beam stress 88.272 kPa and minimum sampled stock gap 23.456 mm. No commands clip. At the original 1.00 s deadline the retimed trajectory still has 32.050 mm error. The original one-second run failed tracking, torque and stress reserve.

The two tested schedules do not establish the minimum feasible duration. The replay is synthetic and contains no contact or hardware measurement. The two cube policy variants share the same command and trace.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_label_roll_retime
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_label_roll_retime.py
```
