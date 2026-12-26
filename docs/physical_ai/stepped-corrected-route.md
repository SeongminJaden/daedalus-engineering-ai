# Stepped datum from the gravity-corrected commissioning release

The 3.9 mm short arm starts at the independently simulated 150 g release from the gravity-correction study. The evaluator verifies both commissioning traces, the achieved release state, the geometry hashes, the calibrated gravity term and its ±0.2 N·m bound. The 4 mm inverse-dynamics model, 36/12 feedback gains, ±4 N·m torque limit, 32 Hz feedback and 256 Hz plant integration retain their commissioned values.

Both keyed approach goals and the governing stepped datum are fixed in the base frame. Each request uses FK from the actual plant's latest achieved joint position. The frozen policy's issued position enters a deterministic position IK solver, initialized with those joints. The controller carries the achieved position, velocity and previous commanded reference across boundaries. A failed exclusion, abstention, IK or registered route gate blocks successors. The route gates cover completion, tracking, clipping, sampled nonadjacent stock gaps, modeled stress and deflection. Terminal joint and speed diagnostics remain recorded under their original task semantics. The nominal control uses its own 4 mm commissioning release and issued commands.

| Mark (mm) | Deadline from release (s) | Tracking error, 3.9 / 4 mm (mm) | Peak stress, 3.9 / 4 mm (kPa) | Peak requested torque, 3.9 / 4 mm (N·m) |
|---|---:|---:|---:|---:|
| (451, 173, 33) | 0.75 | 0.141 / 0.144 | 85.915 / 84.445 | 3.617 / 3.637 |
| (459, 181, 28) | 1.50 | 0.274 / 0.274 | 84.908 / 83.451 | 3.609 / 3.628 |
| (461, 176, 36) | 2.00 | 0.286 / 0.287 | 89.081 / 87.548 | 3.672 / 3.692 |

All three legs used the frozen radial policy branch and passed their gates. No torque commands clipped. The minimum sampled nonadjacent stock gap on the corrected route was 51.763 mm. The governing datum passed the registered 95 kPa stress reserve with 5.919 kPa remaining. The route finished 4.5 s after folded rest, including commissioning.

This is a reused synthetic task with known wall and payload models. The nominal comparison changes the wall, the correction and the achieved release together. The single governing stepped mark does not establish results for the two other stepped datums. Clearance and beam measurements concern sampled simulated states.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_stepped_corrected_route`. Test with `.venv/bin/python -m pytest -q tests/test_embodiment_stepped_corrected_route.py`.
