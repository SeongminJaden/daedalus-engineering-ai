# Transfer of the selected drive to the drain-collar task

The [transfer record](embodiment-ak70-drain-transfer-v1.json) reuses the independently commissioned 100 g AK70 arm release. The frozen radial policy is queried for the registered drain-collar goal at (375, 110, 145) mm. The goal differs from the encoder target and passes the registered separation checks. The historical goal gap is 23.281 mm and the training goal and displacement gaps are 40.471 and 46.251 mm.

The position IK and static gates pass. One 64-tick task movement from the commissioning release passes all nine sampled gates at 2.0 s. Final error is 0.747 mm, peak requested torque 3.342279 N·m, peak stress 70.594 kPa and minimum sampled stock gap 29.089 mm. No commands clip.

This fixture was previously evaluated in synthetic studies. It is distinct from the encoder selection target and is not a fresh held-out task family. The movement starts at the commissioning release, not the encoder endpoint. Installed actuator performance, continuous clearance and hardware outcomes remain unverified.

```sh
python -m projects.manipulator.embodiment_ak70_drain_transfer
python -m pytest -q tests/test_embodiment_ak70_drain_transfer.py
```
