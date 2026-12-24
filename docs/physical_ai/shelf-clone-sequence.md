# Sequential frozen-clone requests on the shelf route

The first 3 s leg is the pinned clone-command trial. For each later site, the supervisor issues a request only after every prior tracking, beam, torque and sampled stock check passes. It computes the observed TCP by FK at the actual terminal joint state. The frozen rotation-augmented model checks training-hull support and predicts a base-frame Cartesian command. Abstention blocks this and all remaining executions. The authored three-site route supplies common goals, deadlines and comparison errors only.

At each issued request, deterministic position IK targets the clone command using the previous achieved joint position as seed. The authored planner continues from the previous terminal reference and inserts the same −1 rad wrist fold at 3/8 of the next joint chord. The plant inherits both achieved joint position and velocity. For each later leg, the two rest-to-rest references take 54 and 90 controller ticks, giving absolute checkpoint deadlines of 3, 7.5 and 12 s. The simulation uses the same 125 g TCP load, 32 Hz controller, 256 Hz plant, gains 36/12 and ±4 N·m clamp. The 1 mm criterion scores the achieved shelf goal. The archive separately retains command errors, achieved-to-command distances, torque, beam, and finite stock-pair checks.

The route has been reused and the support expansion was motivated by an earlier abstention. Results are specific to this frozen synthetic comparison. Continuous clearance and physical hardware remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_sequence > /tmp/shelf-sequence.json
cmp /tmp/shelf-sequence.json docs/physical_ai/embodiment-shelf-clone-sequence-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_sequence.py
```

The gate issued all three requests. Command-to-goal distances were 4.236, 3.689 and 3.069 µm. The achieved goal errors at the three deadlines were 0.821, 0.654 and 0.599 mm; the authored control reached 0.824, 0.652 and 0.596 mm. All three clone-command legs passed the 1 mm tracking criterion and sampled checks. Peak requested torque was 3.95745 N·m, peak stress 96.970 kPa and peak displacement 0.320690 µm. There were zero clipped commands or travel stops. The smallest sampled stock gap was 11.846307 mm. The 3,870 pair checks include duplicate handoff states at adjoining leg boundaries.
