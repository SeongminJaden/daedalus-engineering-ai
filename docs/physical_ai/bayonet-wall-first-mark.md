# First bayonet positioning mark after the 4 mm commissioning hold

The 4 mm short forearm and modeled AK10 shoulder carry a 125 g TCP payload. The first mark uses the achieved joint coordinates, velocities and reference at the end of the pinned four-second movement and half-second hold. The evaluator checks the movement and hold gates, both trace hashes and continuity before making a policy request. It also checks the design, drive inertia, goal list, exclusion bank and policy identity against the bayonet registration.

The frozen adapter receives the arm's achieved TCP and first base-frame goal (448, 172, 34) mm. It uses the registered training-separation guards, inference order and position IK. An issued, reachable command receives the original 16 control ticks (32 Hz) with eight midpoint plant substeps per tick and a ±3.50 N·m clamp. Position, torque clipping, travel, beam and sampled stock checks govern onward handoff at 5 s. The second mark and contact remain outside this single-mark trial.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_wall_first_mark`. Check with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_wall_first_mark.py`. These results concern a reused simulated positioning task and discrete load and stock checks.

The frozen radial policy issued the registered mark exactly. The 0.5 s positioning movement completed with 0.650157 mm terminal error, 82.7505 kPa peak modeled stress, 0.212728 µm peak tip displacement and 51.2460 mm minimum sampled nonadjacent gap. Seven of 16 commands clipped, with a maximum request of 3.603857 N·m against the 3.50 N·m cap. Clipping alone failed the release gate and blocked the second mark.
