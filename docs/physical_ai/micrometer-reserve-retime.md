# Retiming the reserve-limited micrometer continuation

The [simulation record](embodiment-micrometer-reserve-retime-v1.json) extends one selected 3.61 mm arm's final movement from 64 to 80 ticks at 32 Hz. The two-mark prefix, achieved release, policy command, IK target, 150 g payload and native gates are fixed. The original 64-tick forecast reproduces before the new run.

At 64 ticks the requested torque was 3.580472376 N·m, just above the 3.58 N·m reserve. At 80 ticks the simulated peak is 3.561201799 N·m, with 89.925 kPa peak stress, 0.154 mm terminal error, 36.914 mm minimum loaded gap and zero clipped commands. At the old six-second route deadline the tool is still 4.089 mm from the goal. The retimed route passes at 6.5 s.

This is one exploratory rollout on a previously examined fixture. It establishes neither a six-second solution nor independent validation or hardware performance. Keep the failed original deadline with the retimed trace.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_micrometer_reserve_retime
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_micrometer_reserve_retime.py
```
The test runs the simulation by default. Set `MICROMETER_RETIME_REPORT` to the archived report path for a faster evidence-only check.
