# Selecting a shared design for two tasks

The [decision archive](embodiment-frame-multitask-design-choice-v1.json) combines source-bound label-roll and drain-collar evidence. Each task starts independently from the same achieved commissioning release. The selector enumerates the registered 48- and 64-tick schedules, preserves unobserved cells and requires matching releases. The default also requires commissioning at the requested payload.

At 150 g, 2 s per task, 3.70 N·m and 92 kPa, the short 3.56 mm arm with the frozen radial policy selects 64 ticks for each task. The two task traces are distinct. The hull policy abstained on the drain collar. The 4 s sum covers movement only and excludes positioning, return and commissioning.

A 1.50 s deadline on either task leaves insufficient evidence. The 125 g drain-collar task is unobserved. At 90.080 kPa the observed 64/64 pair fails the commissioning stress cap, which is reached at 90.121 kPa. No other arm or clock is inferred. The comparison is retrospective and synthetic, with no physical task sequence or hardware validation.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_multitask_design_choice --query 150 2 2 3.7 92000
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_multitask_design_choice.py
```
