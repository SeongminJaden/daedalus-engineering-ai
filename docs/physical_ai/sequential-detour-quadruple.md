# One 2.5-second first-leg detour trial

This fixed trial quadruples the [original detour's](sequential-detour-replay.md) first-leg intervals to 16, 24 and 40 commands, or 0.5, 0.75 and 1.25 s. The second leg retains 20 periods and a 625 ms duration, conditional on the first passing. The task deadlines are 2.5 and 3.125 s. The original 625 ms and earlier [1.25 s first-leg schedules](sequential-detour-retime.md) remain separate comparisons.

Both planner waypoints and both policy-issued joint endpoints come from the pinned prior replay. Quintic derivatives use each new segment duration. The 32 Hz controller, ±4 N·m torque clamp, taller-base short-arm plant at 256 Hz, zero payload and sampled beam limits remain fixed. The [evidence](embodiment-sequential-detour-quadruple-v1.json) retains the achieved states, applied and requested torques, beam witnesses, and all ten nonadjacent CAD pairs at each saved controller tick. Any positive gaps or overlaps apply only at sampled configurations. The rigid simulation does not model contact response or hardware behavior.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_detour_quadruple > /tmp/quadruple-detour.json
cmp /tmp/quadruple-detour.json docs/physical_ai/embodiment-sequential-detour-quadruple-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_detour_quadruple.py
```

## Observed outcome

The first goal error was 126.020 mm at 625 ms, 212.457 mm at 1.25 s and **1.28470 mm at 2.5 s**. Tracking missed the relaxed 1 mm limit by 0.28470 mm; the second leg remained blocked. First-leg terminal error on the earlier schedules was 80.317 mm at 625 ms and 5.079 mm at 1.25 s. No waypoint or duration was changed after this trial.

None of 80 commands clipped, peak requested torque was 3.580 N·m, and no joint-travel stop occurred. Peak modeled stress of 96.871 kPa and displacement of 0.31183 µm both satisfied their respective 100 kPa and 0.5 µm limits. All 810 nonadjacent stock-pair measurements at the 81 controller states had positive gaps; the smallest was 0.95197 mm at tick 78 (2.4375 s).
