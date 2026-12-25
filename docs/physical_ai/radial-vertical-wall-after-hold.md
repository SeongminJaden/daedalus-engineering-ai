# Placement 02 final two subgoals after the fourth-leg hold

The terminal state of the pinned fourth-leg hold at 6.25 s supplies actual joint positions, velocities and the joint reference. For each remaining registered Cartesian goal, the frozen radial policy receives the achieved TCP position. If it issues a command, the achieved joint position is the only IK seed. The endpoint and 17 equally spaced joint-linear poses are screened for travel, loaded holding torque, beam stress/displacement and ten nonadjacent stock pairs. A passing connection receives 40 controller ticks with the 125 g payload, 40 × 80 × 4 mm short forearm, 32 Hz controller and 256 Hz plant. A failed gate blocks all subsequent requests. Each achieved simulation trace retains its own reference, load witnesses and source hashes.

| Subgoal | Deadline | Terminal error | Peak applied torque | Peak stress | Peak displacement | Minimum sampled gap |
|---|---:|---:|---:|---:|---:|---:|
| 5 | 7.50 s | 0.157810 mm | 3.513757 N·m | 79172.679 Pa | 0.210193 µm | 52.509088 mm |
| 6 | 8.75 s | 0.154054 mm | 3.537712 N·m | 80190.112 Pa | 0.213000 µm | 52.218110 mm |

Both legs completed within the 1 mm deadline gate and passed every modeled gate without clipping or travel stops. The final waypoint was reached on the revised placement clock. The source placement began from a prescribed synthetic reset. Static and controller-tick CAD checks provide finite-pose evidence; continuous clearance, commissioning and hardware performance remain unassessed.

Regenerate with `python -m projects.manipulator.embodiment_radial_vertical_wall_after_hold`.
