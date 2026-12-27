# Intermediate timing for the reserve-limited micrometer route

The [record](embodiment-micrometer-intermediate-clock-v1.json) tests one 72-tick continuation at 32 Hz on the same 3.61 mm arm, 150 g payload, two-mark prefix and achieved release as the [80-tick study](micrometer-reserve-retime.md). The design, policy action, endpoint and controller are fixed. The 64-tick forecast and initial actuation are checked against the archived controls.

| Final movement | Route duration | Peak requested torque | Reserve result |
| --- | ---: | ---: | --- |
| 64 ticks | 6.00 s | 3.580472 N·m | Fails 3.58 N·m cap |
| 72 ticks | 6.25 s | 3.569127 N·m | Passes |
| 80 ticks | 6.50 s | 3.561202 N·m | Passes |

The 72-tick simulation finishes with 0.193 mm tracking error, 89.930 kPa peak stress, 36.920 mm minimum loaded gap and no clipped commands. At 6.00 s the tool is within 1 mm of the goal (0.764 mm), but the reference is still moving. The full route is scored at 6.25 s.

This is the fastest passing schedule among the three tested on a reused synthetic fixture. It does not establish a globally fastest schedule, a held-out result or hardware performance. The failed six-second reserve check remains part of the record.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_micrometer_intermediate_clock
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_micrometer_intermediate_clock.py
```

Set `MICROMETER_INTERMEDIATE_REPORT` to the archived JSON path for an evidence-only test without rerunning the simulation.
