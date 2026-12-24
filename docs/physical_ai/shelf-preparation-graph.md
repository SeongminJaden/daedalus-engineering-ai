# Coupled shoulder and elbow preparation graph

Construct two configuration layers at one-third and two-thirds of the joint chord from the archived nominal detour posture to the selected shelf start. Each layer has three nodes: the unmodified interpolant, a −0.25 rad shoulder and +0.25 rad elbow offset, and the opposite coupled offset. Counter-rotation preserves the sum of shoulder and elbow angles at each node while moving the elbow. The choice in the later layer is independent of the choice in the earlier one. The roster and resolution are fixed before screening.

Join every node to every node in the next layer. Each of the 15 edges is screened once at 17 equally spaced joint configurations. Exact shared configurations reuse their static and CAD checks. The archive retains each edge’s ordered sample IDs, failed sample indices, pose and CAD hashes, failed pair witnesses and result. All nine three-edge routes are considered. A route qualifies only when all three edges pass; shortest Euclidean joint path length then determines selection, with roster order breaking ties.

The 125 g nominal arm, endpoints and limits match the straight and single-midpoint controls. The limits are 4 N·m gravity holding, 100 kPa static forearm beam stress, 0.5 µm displacement, joint travel and positive gaps at all ten nonadjacent stock pairs. The start is an archived moving posture treated at rest for this screen. The graph assigns no time law or stopping maneuver. It supplies finite geometric and stationary-load evidence only.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_preparation_graph > /tmp/shelf-preparation-graph.json
cmp /tmp/shelf-preparation-graph.json docs/physical_ai/embodiment-shelf-preparation-graph-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_preparation_graph.py
```

Four of 15 edges passed, but none of the nine full routes connected. From the start, the −0.25 shoulder / +0.25 elbow node was the only reachable first-layer node. Only the same offset was reachable in layer two; its final edge had seven stock failures. The neutral layer-two node had a passing final edge, but no passing connection from the reachable first-layer node. Across 229 cached configurations, 57 failed stock clearance and 29 exceeded holding torque. The highest holding torque was 4.064 N·m; stress and displacement stayed below their limits throughout.
