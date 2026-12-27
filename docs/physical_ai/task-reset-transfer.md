# Design selection across task and reset

The [transfer screen](../../projects/manipulator/embodiment_task_reset_transfer.py)
seals a minimum-mass choice from indicator evidence before reading the
separate relay records. The selection uses the same frozen policy, payload
and control rates on both sides. The commissioning releases and task traces
are checked for overlap.

| Selection limits | Frozen choice | Relay result |
| --- | --- | --- |
| Registered limits | 3.60 mm | Eligible |
| 91.7 kPa and 3.59 N·m | 3.66 mm | Ineligible, 3.59884 N·m requested |
| 91.7 kPa and 3.57 N·m | Abstain | No development choice |

Under the tighter limits, the 3.60 mm arm passes the relay after the choice
is sealed. The screen preserves the original 3.66 mm choice. The indicator
and relay use different fixtures and commissioning resets, so their effects
cannot be separated. The 3.66 mm indicator uses 48 ticks and its relay
uses 64. This is a retrospective transfer analysis on reused synthetic
records. It supplies no training, independent seed estimate or full-batch
duty result.

The [decision archive](embodiment-task-reset-transfer-v1.json) retains
receipts, margins, trace identities and abstentions.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_task_reset_transfer
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_task_reset_transfer.py
```
