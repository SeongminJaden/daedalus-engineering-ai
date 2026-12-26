# Probe fixture mounting alternatives

The [mounting screen](embodiment-probe-fixture-mounts-v1.json) compares the
original seat frame with a 45° base-yaw mounting and a 45° yaw / −30° pitch
mounting. Each preserves the shared center and the 15° separation between
local seat orientations. Both wall designs retain their own 200 g release
and the frozen XYZ command.

All eight new seeded endpoints reach the requested poses and pass the
4 N·m static torque cap. Peak torque is 3.429 N·m. All eight fail the
95 kPa stress limit and nonadjacent stock clearance. Their peak stress ranges
from 107.636 to 111.444 kPa. No mounting qualifies for both seats on either
wall. The four original endpoints remain controls.

This is a bounded static comparison with hypothetical fixture orientations.
Fixture-body clearance, approach, contact and hardware are unassessed.

Report SHA-256 `ce9a22b54f4c6bb2e25e7a533226b9064a968196774e94f57e5d66248e607d71`.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_probe_fixture_mounts
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_probe_fixture_mounts.py
```
