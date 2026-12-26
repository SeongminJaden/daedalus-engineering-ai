# Joint section and schedule selection on the guide rail

The [selector](../../projects/manipulator/embodiment_guide_rail_section_schedule.py)
compares two commissioned forearm sections and two fixed deadlines under
the same frozen policy and physical limits. Each design uses its own verified
release. Both marks must be allowed and pass before mass and then time are
used to rank candidates. Fixed-section and fixed-schedule baselines use the
same feasibility rule.

| Section | Mass | 0.5 s passes | 1.0 s passes |
| --- | ---: | ---: | ---: |
| 40 × 80 × 3.56 mm | 1.165652 kg | 0/2 | 2/2 |
| 50 × 70 × 3.50 mm | 1.160662 kg | 0/2 | 1/2 |

No candidate meets the 0.5 s deadline. At 1.0 s the joint selector retains
the 40 × 80 mm design at 32 ticks. Fixing that design or fixing the 32-tick
schedule yields the same feasible choice.

The lighter arm's upper mark at 1.0 s was a false allowance. Its predicted
stress was 0.307 Pa below the 92 kPa cap, while the simulation reached
92.300 kPa. Torque and tracking passed. The result exposes a limitation
of the reference-only forecast. It does not establish an uncertainty margin.

The [report](embodiment-guide-rail-section-schedule-v1.json) retains the
candidate traces, decisions and baselines. This selection reuses the
[guide-rail evaluation](guide-rail-gate-test.md). Independent validation,
manufacturing variation and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_guide_rail_section_schedule
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_guide_rail_section_schedule.py
```
