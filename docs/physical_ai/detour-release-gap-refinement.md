# Refining the two tightest second-leg intervals

The smallest sampled gap remains **0.12243177 mm**, between the base column and forearm at the recorded final state, 3.375 s into the task. The smallest new interior measurement was **0.12245573 mm** for that same pair at the interpolated time 3.373046875 s. All 300 new nonadjacent stock-pair checks had positive gaps.

The [refinement archive](embodiment-detour-release-gap-refinement-v1.json) preserves the [successful release leg’s](detour-hold-release.md) 21 controller states and all 210 original pair measurements. For each of its 20 intervals, rank the smaller endpoint minimum first, then the larger endpoint minimum, then the earlier index. The two selected intervals, in rank order, were ticks 19–20 and 18–19. The fixed grid divides each interval into 16 equal fractions and measures all ten nonadjacent hollow-stock pairs at its 15 interior joint-linear configurations. Each new row links both source state digests and carries a distinct interpolation label. The pose times indicate interpolation fractions, not new simulated plant observations.

The 51 distinct configurations together yield 510 pair measurements. The grid does not bound clearance between samples, recover the integrated plant trajectory, or assess interiors of the other 18 intervals. No policy calls, dynamics integration or geometry optimization were run.

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_release_gap_refinement > /tmp/release-gap-refinement.json
cmp /tmp/release-gap-refinement.json docs/physical_ai/embodiment-detour-release-gap-refinement-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_release_gap_refinement.py
```
