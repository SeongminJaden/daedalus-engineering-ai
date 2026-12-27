# Retiming the loaded encoder movement

The [paired record](embodiment-encoder-deep-retime-v1.json) compares the commissioned 64-tick movement with one 80-tick replay. Both use the same achieved 100 g release, frozen radial command, IK endpoint, geometry and design limits. The original movement failed the 3.700 N·m requested-torque budget at 3.706570 N·m.

The 2.5 s replay peaks at 3.701486 N·m, exceeding the budget by 0.001486 N·m. Eight of nine gates pass. Final error is 0.238 mm, peak modeled stress is 86.256 kPa, and minimum sampled stock gap is 51.086 mm. No commands clip. At the original 2.0 s deadline the replay is still 6.406 mm from the goal.

This is a single exploratory timing intervention on a reused synthetic target. Neither schedule qualifies. The next design study should compare a bounded actuator or structural change against the unchanged loaded control, retaining the deadline and torque constraints. Hardware performance, installation fit and continuous collision clearance remain unverified.

```sh
python -m projects.manipulator.embodiment_encoder_deep_retime
python -m pytest -q tests/test_embodiment_encoder_deep_retime.py
```
