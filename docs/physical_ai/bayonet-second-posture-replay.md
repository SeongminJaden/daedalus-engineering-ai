# Second bayonet mark with the selected static IK endpoint

One 1.50 s movement compares the selected wrist-pitch-seed IK endpoint against the original endpoint at the same duration. This clock gave the smallest peak request among the previously tested 1.0, 1.5 and 2.0 s schedules. The comparison is exploratory on a reused task. The policy still commands (457, 183, 26) mm. The posture screen changes the position-only IK solution; it permits orientation to vary. No policy query or new IK search occurs.

Both runs carry the same achieved first-mark joint coordinates, velocity and controller reference at 6.0 s. The controller follows the joint quintic for 48 ticks, with matched 4 mm short arm, modeled AK10 inertia, 125 g payload, 32 Hz controller, 256 Hz midpoint plant, gains and ±3.50 N·m cap. Positioning release at 7.5 s requires the registered completion, tracking, unclipped torque, sampled stock and beam checks. Subsequent contact posture transfer and contact itself remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_bayonet_second_posture_replay`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bayonet_second_posture_replay.py`.

The alternate endpoint passed every positioning gate. Peak requested torque fell from 3.520561 to 3.492906 N·m, with 0/48 clipped commands versus 33/48 for the original solution. Terminal TCP error rose from 0.152152 to 0.416012 mm, within the 1 mm limit. Peak modeled stress was 78.3474 kPa, peak forearm-tip displacement was 0.207626 µm and minimum sampled nonadjacent stock gap was 51.0943 mm. The archive retains the achieved positioning release at 7.5 s.
