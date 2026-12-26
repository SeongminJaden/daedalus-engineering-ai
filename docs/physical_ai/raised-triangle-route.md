# Ordered traversal of the raised triangular fixture

The development experiment uses the three archived world-frame marks in their original order: (443,168,33), (463,168,33), and (453,188,33) mm. Both gauges retain their respective achieved keyed-plate releases, the frozen rotated policy, 125 g payload, 24 ticks per leg and 32/256 Hz clocks. Each successful leg passes its terminal joint position, velocity and controller reference directly to the next request. The first leg is identical to the archived independent trial, so it contributes one existing execution per gauge. Source hashes, stock and beam gates, clipping counts and comparison traces remain available in the artifact.

| Wall | Independent marks | First ordered error | Second ordered request | Third mark |
|---|---|---:|---|---|
| 3.5 mm | 3/3 passed | 0.5323 mm | Excluded at 3.5887 mm training separation | Blocked |
| 4.0 mm | 3/3 passed | 0.5317 mm | Excluded at 3.5894 mm training separation | Blocked |

The achieved displacement to the second goal falls inside the existing 4 mm axial-training exclusion for both arms. That check precedes policy inference. Neither route issued a second command, so tracking, torque, clipping, stress and clearance for the second and third legs remain unassessed. This is an evaluation-protocol stop; the experiment gives no physical route failure or evidence about what the policy would have commanded. The raised fixture is reused development evidence here, and the scheduled cumulative deadlines of 0.75, 1.50 and 2.25 seconds do not imply unexecuted motion.

Run `.venv/bin/python -m projects.manipulator.embodiment_raised_triangle_route` to regenerate and `.venv/bin/python -m pytest -q tests/test_embodiment_raised_triangle_route.py` to verify trace parity, state continuity and failure handling.
