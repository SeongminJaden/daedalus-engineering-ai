# Doubling the first detour leg

Doubling the optimized detour's first-leg duration from 625 ms to 1.25 s eliminated overlap at the 41 achieved controller ticks, but the short arm still missed the relaxed waypoint and both sampled beam limits. The minimum nonadjacent gap was 0.87785 mm between base and forearm at tick 39. The original first leg had 12 sampled overlap ticks. The retimed leg has twice as many samples because both controllers update at 32 Hz.

| First-leg result | Original schedule | Doubled first leg |
|---|---:|---:|
| Error at scheduled first waypoint (mm) | 80.317 | 5.079 |
| Clipped commands | 6 of 20 | 3 of 40 |
| Peak requested torque magnitude (N·m) | 10.421 | 5.421 |
| Peak modeled root stress (kPa) | 259.83 | 157.78 |
| Peak modeled tip displacement (µm) | 0.8621 | 0.5167 |

The relaxed schedule explicitly misses the original 625 ms deadline by design. At that original deadline the goal error was 202.272 mm and the reference had only reached the intermediate midpoint. The 1 mm, 100 kPa and 0.5 µm limits still apply at the relaxed first deadline. The first leg completed without a travel stop. The supervisor blocked the second leg, which retained its original 625 ms duration and would have ended at 1.875 s.

The [archive](embodiment-sequential-detour-retime-v1.json) pins the [original timed replay](sequential-detour-replay.md), uses identical joint knots and frozen policy command endpoints, and only doubles the three first-leg segments to 8, 12 and 20 control periods. Each quintic's velocity and acceleration are evaluated against the new segment duration. The feedback gains, ±4 N·m clamp, 256 Hz midpoint plant, load and beam model are unchanged. The 410 positive CAD pair gaps concern achieved controller states only. They do not establish clearance between ticks, contact response or hardware suitability.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_detour_retime > /tmp/retimed-detour.json
cmp /tmp/retimed-detour.json docs/physical_ai/embodiment-sequential-detour-retime-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_detour_retime.py
```
