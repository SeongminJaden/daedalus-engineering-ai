# Shelf transfer from a matched starting TCP position

The previous paired comparison used the same joint vector on both arms and placed their initial TCPs 20 mm apart. This control takes the short arm’s initial base-frame TCP as the nominal arm’s position-only IK target. It uses the original joint seed, the established 0.1 mm tolerance, joint travel limits, 70 iterations per seed and 2700 kg/m³ density. The solver includes its registered deterministic bent-seed fallback. Only a reached, in-limit solution enables a policy request. The archive reports the solver’s unloaded static torque screen separately from gravity-only holding with the 125 g payload.

Initial placement is prescribed at rest. Its preparation motion and orientation are outside this comparison. The gate sees the nominal FK position actually achieved by IK, including its residual. The planner applies the same elbow-reflection rule to the new joint start; matching the original joint angles is no longer required. Later checkpoints use achieved joint position and velocity, and continue only after all checks pass. The short control, nominal common-joint-start abstention, frozen weights, task goals, 3 / 7.5 / 12 s deadlines and torque, beam and stock criteria come from pinned records. No shelf fitting or schedule search takes place.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_matched_start > /tmp/shelf-matched-start.json
cmp /tmp/shelf-matched-start.json docs/physical_ai/embodiment-shelf-clone-matched-start-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_matched_start.py
```

Initialization matched position within 4.481 µm at a 0.209336 rad joint-vector change and 3.790 N·m peak modeled static holding torque with payload. The nominal entry was 4.586 mm inside training support and issued a command. At the 3 s deadline the achieved TCP missed the goal by 68.010 mm. Requested torque peaked at 5.635 N·m and clipped on 79 of 96 updates. Stress reached 104.442 kPa against 100 kPa, while 0.428 µm displacement passed the 0.5 µm criterion. Nine of 970 stock checks found base-column/forearm material overlap, including the prescribed start (ticks 0 through 8). The rigid plant has no contact response; these simulated tracking results do not represent an executable collision-free movement. The two successors remained blocked. The short control passed all three deadlines.
