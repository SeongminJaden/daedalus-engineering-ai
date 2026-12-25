# Can the arm inspect both shim tabs without resetting?

Two walls had each reached both synthetic shim-tab centers when each inspection began at its own AK10 commissioning release. This experiment holds those positions and deadlines per stop fixed and changes the start of the second inspection. The predeclared orders are A then B and B then A on each design. Each first leg references its original successful run. The second policy query uses FK at the preceding terminal joint angles; any issued motion must inherit the achieved velocity and last controller reference as well. Deadlines from release are 0.5 and 1.0 s. A failed first leg blocks its successor. There is no teacher fallback or policy update.

| Wall | A → B signed support margin | B → A signed support margin |
|---|---:|---:|
| 3.5 mm | +12.393 mm | +12.454 mm |
| 4.0 mm | +12.396 mm | +12.458 mm |

A positive margin is the largest signed facet residual of the final frozen support gate. All four handoff requests were outside support. Both orders therefore passed one of two stops on each wall. Neither wall qualifies for a mission requiring either complete order, though every corresponding independent-site control passed. No second command, IK solution or simulated motion exists. The result identifies a policy support limitation for these achieved states; second-leg mechanical feasibility remains unknown. These are reused evaluation points under a new ordered protocol, with no hardware measurements.

Regenerate using `.venv/bin/python -m projects.manipulator.embodiment_shim_tab_order`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_shim_tab_order.py`.
