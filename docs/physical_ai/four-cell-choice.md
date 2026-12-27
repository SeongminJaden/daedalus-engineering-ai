# Design selection across four task conditions

The [selector](../../projects/manipulator/embodiment_four_cell_choice.py)
requires a design to pass both fixtures at both resets. It chooses the
lowest-mass eligible arm. Missing evidence remains unknown unless an observed
failure already rules out the arm. The comparison uses eight archived
64-tick simulations at 150 g.

| Stress cap | Torque cap | Eligible walls | Minimum-mass choice |
| --- | --- | --- | --- |
| 92.0 kPa | 3.70 N·m | 3.60, 3.66 mm | 3.60 mm |
| 91.7 kPa | 3.70 N·m | 3.66 mm | 3.66 mm |
| 91.7 kPa | 3.59 N·m | None | Abstain |

The original indicator alone selects 3.66 mm under the tightest caps.
Both relay executions exceed the torque cap. The lighter arm exceeds the
stress cap on both indicator executions. The indicator-only choices are
sealed before reading the additional records in the audit. The four-cell
choice reuses all cells and is retrospective. Shared resets and fixtures
limit independence. Full-batch duty and hardware performance remain unknown.

[Report](embodiment-four-cell-choice-v1.json). Reproduce with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_four_cell_choice`.

[Discrete wall coverage](four-cell-wall-coverage.md) retains missing offset and task combinations.
