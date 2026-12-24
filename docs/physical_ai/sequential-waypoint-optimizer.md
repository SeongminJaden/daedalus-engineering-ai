# Automatic local repair of the early waypoint

A bounded local solver produced a path with positive CAD gaps for all ten nonadjacent stock pairs at all 57 verification poses. Its smallest measured gap was **0.05862650 mm** at the unchanged final IK endpoint. Within the modified early portion, the smallest gap was **1.34233837 mm** at parent index 5.25. The unchanged control intersected at indices 4.75 and 5.0, reaching **17.86705 mm³** common volume.

The solver starts with the [previously tested early waypoint](sequential-early-waypoint.md) and varies only its shoulder and elbow angles, bounded to ±0.20 rad relative to that waypoint. Each rectangular hollow stock is represented by four rectangular wall boxes. For each of 16 base/forearm wall pairs, the surrogate takes the largest signed projection gap across face normals and stable edge cross-product axes. A positive projected gap separates that wall pair. The minimum across wall pairs and 15 movable half-index poses is the search objective. This piecewise analytic score carries no guarantee between samples.

Bounded Nelder–Mead reached its cap of 72 evaluations after 39 iterations. The best tested change was **+0.01968240 rad shoulder and −0.19994807 rad elbow**. The minimum signed projected margin on the search grid increased from −0.38676 to +3.20516 mm. The solver preserved all remaining waypoint coordinates, including both saved policy IK endpoints. It made no policy calls.

The [archive](embodiment-sequential-waypoint-optimizer-v1.json) keeps every objective evaluation, the termination reason, and OpenCascade distances/common volumes for the candidate and control. The CAD stage includes quarter-index observations between the solver's early half-index poses and checks all ten nonadjacent pairs. Every sampled joint state satisfied the travel limits. This is a geometric candidate for later tracking and beam testing. Swept clearance, trajectory timing, tracking and physical suitability remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_sequential_waypoint_optimizer > /tmp/waypoint-optimizer.json
cmp /tmp/waypoint-optimizer.json docs/physical_ai/embodiment-sequential-waypoint-optimizer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_sequential_waypoint_optimizer.py
```
