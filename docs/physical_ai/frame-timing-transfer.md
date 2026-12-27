# Timing selection and retrospective ceramic transfer

The [timing study](../../projects/manipulator/embodiment_frame_timing_transfer.py) compares 16 and 24 ticks on two recorded dowel command starts. Both clocks pass the registered gates within 0.75 s per command. The selection minimizes worst requested torque with a shorter-clock tie break. It selects 24 ticks, reducing the worst dowel torque from 3.692085 to 3.533013 N·m. The first mark's torque rises slightly.

The [record](embodiment-frame-timing-transfer-v1.json) seals the development decision before scoring the ceramic command. At 24 ticks the ceramic mark passes with 0.574 mm terminal error, 3.505577 N·m peak requested torque and 87.711901 kPa peak stress. The earlier 16-tick result failed the 92 kPa stress cap at 92.871798 kPa. Neither run clipped torque.

The prior ceramic outcome was already known. This is retrospective transfer, with no ceramic result used by the selector. The dowel comparisons share the recorded 16-tick starts, including the first achieved state for the second mark. A continuous 24-tick two-mark route has not been established. The study does not establish contact, bore alignment or hardware performance.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_timing_transfer
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_timing_transfer.py
```
Set `FRAME_TIMING_REPORT` to the archived JSON for the focused evidence checks.
