# Recompute a gauge decision from the selection split

The receipt consumer authenticates the packaged payload decision dataset and requests its design-selection view. It reconstructs each gauge’s complete set of three route marks at both 125 and 150 g from the group and mark identifiers. It checks mark status and all six original gates, computes observed maximum torque, stress and tracking error directly from mark metrics, then subtracts each peak or design mass from its registered cap. Each controlling mark is identified in the receipt. Missing evidence prevents a pass; known violations remain failures. The eligible gauge with minimum combined forearm-plus-drive mass wins, with wall ID breaking ties. Only after selection does the consumer compare its answer and margins with the archived assessments.

The registered and mass-reserve contexts choose 3.5 mm. The stress-reserve context chooses 4 mm: the 3.5 mm gauge’s observed 98.588 kPa exceeds the 95 kPa cap by 3.588 kPa. Torque reserve, tracking reserve and combined mass-plus-stress reserve all yield an empty feasible set and a null choice. These six contexts reuse twelve simulated selection marks. The split permits retrospective design evaluation only. Policy training and transfer-fixture scoring are outside this receipt.

For one registered context:

```sh
.venv/bin/python -m projects.manipulator.embodiment_payload_decision_receipt --context stress_reserve
```

Repeat the option for additional contexts. With no options the module emits the canonical six-context archive. Run `.venv/bin/python -m pytest -q tests/test_embodiment_payload_decision_receipt.py` to check exact regeneration, limiting-mark reconstruction, missing scenarios, split leakage and source tampering.
