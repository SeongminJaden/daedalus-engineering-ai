# Replaying the sampled-clear detour at the original deadlines

The planner detour missed the first deadline by a wide margin. At 625 ms its Cartesian error was **80.317 mm**, compared with **0.817 mm** on the direct control. Six of 20 commands hit the ±4 N·m clamp; peak requested magnitude reached 10.421 N·m. The rigid simulation completed the leg without a travel stop. Sampled forearm stress peaked at 259.83 kPa and displacement at 0.8621 µm, exceeding both 100 kPa and 0.5 µm scenario limits. The supervisor blocked the second leg. The direct control passed both deadlines and had no clipped commands.

The [source planner](sequential-waypoint-optimizer.md) supplied the two intermediate knots. The [replay archive](embodiment-sequential-detour-replay-v1.json) retains the original donor requests, commands and both saved IK endpoints. No new policy action was issued. First-leg intervals have 4, 6 and 10 control periods (125, 187.5 and 312.5 ms). This rounds parent grid indices 3/16 and 8/16 to boundaries at ticks 4 and 10 of 20. Each interval uses a rest-to-rest quintic reference. Actual joint position and velocity carry across intermediate boundaries without reset. The second leg reserves 20 periods and executes only after the first tracking and beam checks pass.

Both branches use the registered taller-base short arm with matched controller and plant, 32 Hz command updates, 256 Hz explicit-midpoint integration, zero payload and the original goal tolerances. The archived direct supervisor would re-query the policy after success; the detour deliberately freezes those command endpoints. Only the first leg was executed in both branches up to the detour's abort.

CAD checked ten nonadjacent pairs at each of the detour's 21 achieved controller states. Interference occurred at ticks 9 through 20, peaking at 5,838.28 mm³ common volume at tick 11. The direct control had interference at ticks 8 through 15. These are sampled configurations of a rigid dynamics model without contact response; the earlier geometrically clear samples did not predict the achieved motion at this timing. No continuous clearance or hardware feasibility was assessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_detour_replay > /tmp/short-detour-replay.json
cmp /tmp/short-detour-replay.json docs/physical_ai/embodiment-sequential-detour-replay-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_detour_replay.py
```
