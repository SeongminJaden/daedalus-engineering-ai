# Shoulder duty budget across repeated visits

The [budget screen](../../projects/manipulator/embodiment_shoulder_duty_budget.py)
uses time-weighted applied shoulder torque from the archived commissioning and
station traces. It counts commissioning once and requires continuity of achieved
position, velocity and reference state. Missing returns receive an explicit
time allocation and remain unverified.

With one indicator visit, commissioning plus task RMS is 3.4620 N·m for the
3.60 mm arm and 3.4738 N·m for the 3.66 mm arm. Both meet the illustrative
3.50 N·m RMS and 3.70 N·m peak limits.

Four alternating visits require three returns to the recorded start states.
Allocating 0.25 s to each return leaves aggregate return RMS limits of
3.4669 and 3.2938 N·m respectively, with the same 3.70 N·m peak limit.
The return trajectories have not been simulated. Even zero return torque
cannot satisfy the tighter 3.30 N·m RMS limit for either design.

The [archive](embodiment-shoulder-duty-budget-v1.json) records the source hashes,
conditional visit rosters and remaining squared-torque budgets. These are
joint-side illustrative constraints. Motor heating, cooling, regeneration and
hardware duty ratings remain unassessed.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_shoulder_duty_budget
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_shoulder_duty_budget.py
```
