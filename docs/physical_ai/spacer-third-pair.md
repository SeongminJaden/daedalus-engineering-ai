# Prospective check of the two-pair stress-budget choice

The corrected 3.9 mm arm passed an 87 kPa budget on the first 150 g spacer pair and exceeded it on the second. This experiment therefore freezes the lightest design that met the existing budget on both pairs. The choice is the nominal 4.0 mm arm. Its receipt binds all eight observed design/mark measurements from those pairs before the new goals are selected or any new policy query is made. The corrected arm is retained as a comparison.

The next pair is selected by the original geometry-only rule. It keeps the same eight base-frame corners, order, span and training exclusions. The history bank additionally excludes both previous pairs' goal coordinates and actual request displacements, including the previously measured timing and payload variants. Three of 56 ordered pairs remain geometrically eligible. The first eligible pair is (453, 174, 27) to (453, 187, 36) mm. Its selection and the prior design receipt are bound in the pre-inference seal. Each design starts at its own pinned 150 g release, follows two 16-tick marks with the frozen policy, and carries actual joint state and reference forward. A rejected first mark blocks its successor.

| Design | Mark 1 / mark 2 error (mm) | Peak requested torque (N·m) | Peak stress (kPa) | 87 kPa margin (kPa) |
|---|---:|---:|---:|---:|
| Corrected 3.9 mm | 0.304 / 0.419 | 3.686 | 87.923 | −0.923 |
| Selected nominal 4.0 mm | 0.306 / 0.421 | 3.706 | 86.413 | +0.587 |

Both arms passed the registered physical gates, including the 100 kPa task stress cap, and completed in 1.0 s from release. Only the preselected nominal arm passed the additional 87 kPa budget. The post-execution oracle agrees; the selected design incurs zero mass and time regret on this pair. The 3.70 N·m reserve is a separate context and was not required for this stress-budget test.

This is prospective evidence for a third disjoint pair at 150 g within one geometry-screened fixture family. The two commissioning releases, policy and training sources are shared with earlier tests; 53 other ordered pairs remain unexecuted. The result does not establish fixture-family, payload or hardware generalization.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_third_pair`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_third_pair.py`.
