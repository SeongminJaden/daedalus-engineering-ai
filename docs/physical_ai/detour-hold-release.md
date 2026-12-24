# Releasing the frozen second leg after a fixed hold

The short arm passed the new 3.375 s protocol. The original first-waypoint check failed at 2.5 s with 1.28470 mm error; the original supervisor's second leg remains recorded as blocked. This separate protocol checks release exactly once at 2.75 s, after all eight prescribed hold commands. The release error was 0.63858 mm and the original second leg then finished at 3.375 s with **0.10492 mm** error.

The release gate requires a complete eight-period hold with no travel stop or clipping, terminal error at most 1 mm, passing sampled hold beam limits and positive gaps for all ten nonadjacent stock pairs at all nine hold states. It ignores the earlier first in-tolerance sample as a release event. The [archive](embodiment-detour-hold-release-v1.json) verifies the [hold](detour-terminal-hold.md) and [frozen second-leg source](sequential-detour-quadruple.md). It carries actual position and velocity from the hold, retaining the original reference start and endpoint and control/plant models. There is no new policy request, re-fit or altered endpoint.

The second leg used 20 commands at 32 Hz and 256 Hz rigid-plant integration. Peak requested torque was 2.726 N·m with zero clipping and no travel stop. Peak stress was 74.319 kPa (limit 100 kPa); tip displacement reached 0.22865 µm (limit 0.5 µm). All 210 nonadjacent stock checks on the 21 achieved controller states had positive gaps. The smallest was 0.12243 mm at the final state, between base column and forearm. That is a sampled rigid-stock result, with intersample clearance, contact response and hardware suitability unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_hold_release > /tmp/detour-hold-release.json
cmp /tmp/detour-hold-release.json docs/physical_ai/embodiment-detour-hold-release-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_hold_release.py
```
