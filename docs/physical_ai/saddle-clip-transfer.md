# Saddle-clip fixture transfer from two commissioned releases

Two authored inspection datums represent opposite ears of a synthetic saddle clip. The base-frame targets, in order, are (453, 184, 35) and (444, 177, 41) mm. Both were fixed before inference. The protocol allows 16 controller ticks (0.5 s) per datum. It pairs the gravity-corrected 3.9 mm arm with its nominal 4 mm control, using a 150 g TCP payload, each arm's own achieved commissioning state, the existing 32/256 Hz controller and plant, and the original route gates. The second request requires a passing first leg and carries the achieved joint position, velocity and reference. Only Cartesian goals represent the clip; the simulation has no clip contact or sensing.

The task family and goals are new to the pinned fixture bank. Before inference the evaluator binds the ordered targets, design hashes, achieved releases, training-only policy hash, task bank and gates. Each request must clear the inherited goal/displacement exclusions, including a 4 mm minimum distance from each registered training group. A failed entry retains the geometry and exclusion witness, with policy, IK and physical metrics absent.

| Design | First request's nearest training displacement | First mark | Second mark |
|---|---:|---|---|
| 3.9 mm, gravity-corrected | 2.335517 mm, octant group | Excluded before inference | Blocked |
| 4.0 mm, nominal | 2.335713 mm, octant group | Excluded before inference | Blocked |

The first Cartesian goal itself was 10.488 mm from the nearest registered training goal. Its displacement from each achieved release still failed the separation rule. Across the four scheduled design/mark cases there were zero policy calls and zero dynamic mark executions. Neither design has measured mark tracking, torque, stress or clearance here. The goals were retained after exclusion. The new family shares commissioning provenance with earlier fixtures, and this outcome establishes no physical design ranking or generalization result.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_saddle_clip_transfer`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_saddle_clip_transfer.py`.
