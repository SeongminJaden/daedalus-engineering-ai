# Policy-conditioned selection across standoff tasks

The [selector](../../projects/manipulator/embodiment_stratified_design_choice.py)
combines pinned ejector, lattice and stratified records. It verifies trace
lineage, deduplicates shared commands, and requires an executed passing
record for every mandatory task under the requested policy. It uses
inclusive mass, stress, torque, tracking and duration caps.

| Required tasks and caps | Combined policy | Frozen policy |
| --- | --- | --- |
| Ejector, lattice, 95 mm at registered caps | 3.59 mm | No selection |
| Same tasks, 91 kPa stress cap | 3.61 mm | No selection |
| Same tasks, 91 kPa and 3.562 N·m | No selection | No selection |
| All four tasks at registered caps | No selection | No selection |

At 95 mm the frozen policy abstained. At 45 mm both methods issued a
command and the forecasts withheld execution. Those physical outcomes
remain unassessed. Six unique synthetic plant traces support the selection.
The result is retrospective and shares commissioning releases across tasks.

The [decision record](embodiment-stratified-design-choice-v1.json) preserves
per-task margins and missing evidence. No new simulation or training was
performed. Selection does not certify a complete physical batch or hardware.

Reproduce with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_stratified_design_choice`.
