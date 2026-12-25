# Prospective task-conditioned wall choice for a cable-guide datum

The empirical rule uses two development families. Bayonet supplies the 0.75 N raw contact verdict for each wall. Bracket supplies each wall's observed free-space positioning verdict. Within each category it selects the lightest forearm that passed every applicable gate. No passing observation yields no selection. This is a categorical design rule from one development family per category; the underlying Cartesian action policy remains frozen.

Before inference, the evaluator hashes the fitted rule with the free-space cable-guide alignment specification: one base-frame target at (453, 178, 35) mm, 16 controller ticks, a 125 g payload and a 3.50 N·m cap. It excludes prior goals and displacements, including bracket, and checks cube training separation. Each 4 mm and 3.5 mm AK10 assembly carries its own archived commissioning release into the trial. Both receive the same policy, IK, 32/256 Hz control/plant clock and tracking, beam and stock gates. A contact-only selection is scored on the same executions for comparison. Selection uses no cable-guide outcomes.

This is a synthetic positioning target. The evaluation models neither cable handling nor contact. Each wall retains its own commissioning history. One target cannot establish population-level selection accuracy.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_cable_guide_wall_selection`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_cable_guide_wall_selection.py`.

The rule selected 3.5 mm for positioning and 4 mm for nominal contact. On the new datum the selected 3.5 mm arm passed with 0/16 clips, 3.428592 N·m peak requested torque, 0.298659 mm terminal error and 90.9597 kPa peak stress. The contact-only 4 mm choice clipped 7/16 commands, with 3.568797 N·m peak, 0.346033 mm error and 82.8526 kPa stress. Both used the frozen radial branch, issued the specified target exactly and passed the remaining physical gates. The exclusion bank contained 161 goals and 234 displacements.
