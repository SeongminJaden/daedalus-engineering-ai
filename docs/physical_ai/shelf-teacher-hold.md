# Four settling ticks after shelf teacher retiming

At the 3.125 s deadline the saved teacher-commanded 20-tick movement passed its mechanical screens but missed the Cartesian target. This fixed follow-up retains that failure and starts exactly there. It holds the final joint reference for four controller periods (0.125 s), with the achieved joint angles and velocities, 32 Hz feedback, 256 Hz plant, unchanged load, section, gains and limits. The original 16-tick failed movement remains a separate archived control.

Release at 3.25 s requires the original 1 mm tracking criterion, no travel stop or clipping, and passing sampled stress, displacement and stock checks for the hold. No intermediate pass triggers early release. If released, site two uses its original 16 periods and ends at 3.75 s from folded rest. The frozen policy receives the actual TCP; only an explicit abstention permits the deterministic teacher to supply a goal. The plant and reference carry across the handoff. A failed second leg remains recorded.

This single exploratory extension on the reused synthetic shelf path adds 0.125 s to the retimed schedule and 0.25 s to the original. It does not expand learned policy coverage or establish continuous clearance or hardware performance.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_shelf_teacher_hold`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_shelf_teacher_hold.py`.
