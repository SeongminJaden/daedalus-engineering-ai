# Ceramic-nest transfer on the selected arm

The [transfer study](../../projects/manipulator/embodiment_frame_ceramic_transfer.py) registers one synthetic target at [438, 159, 41] mm before policy inference. It is a 12 mm side standoff from a [426, 159, 41] mm datum. The selected short arm starts from its verified commissioning release with the same 125 g load, 32/256 Hz controller/plant and 16-tick budget.

The [record](embodiment-frame-ceramic-transfer-v1.json) passes the registered admission checks. The target is 9 mm from the nearest recorded historical goal. The minimum training goal and displacement gaps are 25.929 and 7.288 mm. Both frozen methods issued the same command, so one simulation serves both decisions.

The terminal position error is 0.714 mm and peak requested torque is 3.657306 N·m. There are no clipped commands and the minimum sampled stock gap is 47.449 mm. The modeled stress reaches 92.871798 kPa, exceeding the 92 kPa cap by 0.871798 kPa. The engineering gate fails despite the native motion checks passing.

This is one authored target with a shared commissioning state and supplied frame. It provides no evidence of a policy advantage, bore alignment, contact, continuous-time safety or hardware performance. The target was not replaced after the failure.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_ceramic_transfer
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_ceramic_transfer.py
```
Set `FRAME_CERAMIC_REPORT` to the archived JSON for the focused evidence checks.
