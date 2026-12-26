# Reed-switch bracket transfer

The [sealed task and result](embodiment-reed-switch-transfer-v1.json) use
two newly authored bracket datums at [443, 175, 31] and [452, 184, 34] mm
in the base frame. The frozen equivariant policy, 4.1 mm arm, 200 g payload,
16-tick legs and registered physical limits were unchanged. The shared
commissioning release is reused.

The first mark passes the simulated gates with 0.272 mm terminal error.
The next request, computed from the achieved state, is 1.160 mm from a
training displacement. The registered 4 mm exclusion rejects it before
policy inference. The second trajectory and full-route success remain
unassessed. The maximum sampled stress on the executed mark is 90.189 kPa.
No hardware was measured.

The fixture is new to this evaluation and the task specification is hashed
with the policy and limits. The study is a synthetic transfer test. It is not
an independently collected physical benchmark. Preserve the exclusion when
comparing future policies and report any change to the exclusion separately.

```sh
.venv/bin/python -m projects.manipulator.embodiment_reed_switch_transfer
.venv/bin/python -m pytest -q tests/test_embodiment_reed_switch_transfer.py
```
