# Transferring the frozen shelf clone to the nominal forearm

The archived short control and nominal arm share the same joint start, zero initial velocity, three base-frame goals and frozen Cartesian displacement model. The verified nominal assembly has a 165.462 mm forearm versus 145.462 mm for the short control. Both retain the 4.5 mm forearm wall and 90 × 150 mm base. The 125 g TCP load, gains 36/12, 32/256 Hz controller and plant, ±4 N·m clamp, authored wrist fold and 3, 7.5 and 12 s deadlines are common. Any issued command uses the receiving arm’s IK, mass properties, FK, beam and stock geometry. The first IK seed uses the same elbow reflection. Later requests require a passed predecessor.

The common joint seed places the two TCPs 20 mm apart. Short-arm entry fell 4.582 mm inside the support hull. The nominal arm started at (547.966, 178.779, −10.961) mm. Reaching the first goal would require a −67.966 mm X displacement, outside the policy support by 12.966 mm. The nominal gate abstained, and the remaining two sites stayed blocked. Nominal tracking, torque, beam demand and clearance are unassessed. The short control passed all three checkpoints with 0.821, 0.654 and 0.599 mm errors. These results apply to this shared joint start and reused synthetic shelf task. They do not establish a nominal-arm reachability or structural failure.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_morphology > /tmp/shelf-morphology.json
cmp /tmp/shelf-morphology.json docs/physical_ai/embodiment-shelf-clone-morphology-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_morphology.py
```
