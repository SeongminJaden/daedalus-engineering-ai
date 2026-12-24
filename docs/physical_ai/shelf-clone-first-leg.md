# Executing the first shelf command

The frozen rotation-augmented clone supplies one base-frame XYZ command from the hash-pinned shelf entry. The evaluator verifies that the frozen model reproduces the issued command at the saved starting TCP. The reference comparison uses the existing authored 3 s fold to the original Cartesian goal. The baseline and unrotated policies abstained at this same request.

Both arms of the comparison share the short 4.5 mm-wall forearm, 125 g TCP point mass, start position and zero velocity. Deterministic position IK solves for the commanded endpoint from the same elbow-reflected seed as the authored control. The planner adds a −1 rad wrist offset at 3/8 of the joint-space chord. The controller follows the two quintic segments for 36 and 60 ticks at 32 Hz on the 256 Hz plant, with gains 36/12 and a ±4 N·m cap. The clone supplied neither joint knots nor actuator commands.

At 3 s the achieved TCP is scored against the original goal (1 mm) and separately against the issued command. Sampled physical checks use the existing 100 kPa beam stress, 0.5 µm displacement and positive gap criteria for ten nonadjacent stock pairs at each controller state. These comparisons cover one synthetic checkpoint on a reused route. Later waypoints, swept clearance and hardware operation remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_first_leg > /tmp/shelf-first-leg.json
cmp /tmp/shelf-first-leg.json docs/physical_ai/embodiment-shelf-clone-first-leg-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_first_leg.py
```

At 3 s the clone-command trial achieved 0.820685 mm error to the shelf goal and 0.823681 mm to the issued command. The authored control achieved 0.823672 mm to the goal. Both passed all sampled checks with zero clips and zero travel stops. Peak torque was 3.957450 N·m in the trial, peak stress was 95.039483 kPa and peak displacement was 0.306671 µm. The minimum sampled stock gap was 11.846307 mm in both runs, at their shared start.
