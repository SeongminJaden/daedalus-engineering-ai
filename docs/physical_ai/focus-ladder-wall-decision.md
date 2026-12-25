# Selecting a wall from two commissioned AK80 episodes

The versioned package joins actual 3.5 and 3.6 mm AK80 runs on a single focus ladder. Both use the same folded commissioning seed, target positions, 125 g TCP load, frozen policy, phase reference schedules and physical gates. Distinct arm identities, movement and hold hashes, release states, commands and achieved task-state hashes preserve the effects of the design change. Validation reads the pinned baseline commissioning, baseline focus task and thicker candidate archives. No fixed-load structural estimate enters the labels.

Each candidate needs a qualifying commissioning release and two passing task marks. The finite scenario caps apply to combined forearm-plus-drive mass, per-mark requested absolute peak joint torque, and per-mark peak root stress. Positive signed margins are available reserve. Missing observations keep null margins and cannot qualify. An observed failure or budget overrun excludes a candidate. Among eligible options the frontier minimizes mass, worst torque and worst stress; the decision takes its lightest member, then wall identifier on exact mass ties.

| Inclusive budget | Eligible frontier | Lightest choice |
|---|---|---|
| Registered 1.30 kg, 4 N·m, 100 kPa | 3.5 and 3.6 mm | 3.5 mm |
| 1.20 kg mass alone or 3.50 N·m torque alone | 3.5 and 3.6 mm | 3.5 mm |
| 90 kPa stress | 3.6 mm | 3.6 mm |
| 87 kPa stress or 3.20 N·m torque | Empty | None |

The 90 kPa case is an illustrative round 10% reserve on the original 100 kPa gate, introduced after observing both designs. At the second mark the 3.5 mm wall exceeds that scenario cap by 14.883 Pa, while the 3.6 mm wall retains 1,750.147 Pa. The heavier wall adds 8.311 g and 0.020130 N·m of peak task torque. These model-based margins are sensitive to thresholds; the scope is retrospective comparison on two synthetic episodes, with no independent validation, measured stock variability or actuator rating inferred.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_focus_ladder_wall_decision`. Validate a saved package by passing `--validate docs/physical_ai/embodiment-focus-ladder-wall-decision-v1.json`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_focus_ladder_wall_decision.py` for regression checks.
