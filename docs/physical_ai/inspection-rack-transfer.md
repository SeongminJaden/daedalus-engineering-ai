# Policy support on a separated inspection rack

The [rack evaluator](../../projects/manipulator/embodiment_inspection_rack_transfer.py)
uses two base-frame targets at (410, 230, 85) and (410, 230, 110) mm.
The frozen cartridge section choice and policy are unchanged. The fixture
must be at least 20 mm from each goal in the pinned historical bank and
must also pass the existing training spacing screen. The nearest of 170
historical goals is 63.095 mm and 81.277 mm away, respectively.

Both arm designs abstain at the first target. The request is 59.617 mm
outside the frozen policy support. The second target is blocked and no
dynamic trajectory is executed. Independent position IK reaches all four
design–target endpoints within 0.012 mm. All pass the static stock,
joint-travel, mass, holding-torque, stress and displacement screens.
Maximum modeled holding torque is 3.214 N·m and maximum stress is
80.449 kPa.

The IK results are diagnostics and never replace policy commands.
Static endpoint feasibility does not establish a feasible route. The
[report](embodiment-inspection-rack-transfer-v1.json) preserves the policy
abstentions, blocked legs and endpoint witnesses. Historical separation is
limited to the pinned bank, not a general distribution guarantee.
No contact, hardware or learned-policy performance is established.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_inspection_rack_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_inspection_rack_transfer.py
```
