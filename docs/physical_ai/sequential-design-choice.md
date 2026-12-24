# Choosing a frozen arm-policy pair for two ordered routes

At an equal budget of 20 synthetic training records (12 shared and eight design-specific), both short and nominal policies abstained at the first waypoint of both routes. Neither arm qualified. With eight additional training records the short policy completed all four waypoints; there is no registered nominal model at that budget. The available evidence identifies one qualifying arm-policy pair and leaves the effect of arm length at the higher budget unresolved.

| Arm | Training records | Completed routes | Worst terminal error | Peak root stress | Peak tip displacement |
|---|---:|---:|---:|---:|---:|
| Short | 20 | 0/2 | Unassessed | Unassessed | Unassessed |
| Nominal | 20 | 0/2 | Unassessed | Unassessed | Unassessed |
| Short | 28 | 2/2 | 0.81743 mm | 75.733 kPa | 0.23180 µm |
| Nominal | 28 | Unassessed | Unassessed | Unassessed | Unassessed |

The [decision evidence](embodiment-sequential-design-choice-v1.json) links each assessed waypoint to its full source row by digest. It reuses both [short-arm route results](sequential-route-holdout.md) and queries the pinned nominal model using nominal forward kinematics. Both designs have the same initial joint coordinates, zero velocity, absolute Cartesian targets and deadlines. Each route requires both waypoints to finish within 1 mm and satisfy the modeled 100 kPa root stress and 0.5 µm tip displacement limits. The supervisor uses a ±4 N·m simulation clamp, 32 Hz feedback and a 256 Hz plant for each issued 625 ms leg. An abstention blocks the next waypoint, so no dynamics or beam demand exists on those routes. The two authored routes provide reused synthetic evaluation evidence. Collision clearance, manufacturing suitability, and physical actuator and material capacities remain unassessed.

Generate the original fitted report as in the [parent experiment](sequential-policy-augmentation.md). Reproduce the decision without refitting:

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_design_choice /tmp/daedalus-design-support-expansion.json > /tmp/paired-design-choice.json
cmp /tmp/paired-design-choice.json docs/physical_ai/embodiment-sequential-design-choice-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_design_choice.py
```
