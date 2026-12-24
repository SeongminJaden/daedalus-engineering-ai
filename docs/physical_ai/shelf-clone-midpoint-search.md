# Single-joint midpoint detours for nominal shelf preparation

Use the same 125 g nominal assembly and endpoint joint vectors as the straight preparation and archived-waypoint controls. Compute the arithmetic midpoint in joint coordinates. Independently offset base yaw, shoulder, or elbow by −0.25 or +0.25 rad. All other midpoint joints stay fixed. Roster and offset magnitude are fixed before screening. Each of the six paths has 65 positions: 32 intervals per leg, counting the shared midpoint once. A witness at index 32 is the offset midpoint.

At each sampled position, screen joint limits, static gravity holding torque with the point payload, forearm stress, tip displacement and ten nonadjacent CAD pairs. Retain failed constraints and material-overlap witnesses for all candidates. Select the shortest total Euclidean joint-space distance only among complete sampled passes, with roster order breaking ties. Interpolation has no assigned duration and the source detour start has nonzero recorded velocity. Source and destination at-rest load estimates do not establish a braking transition, dynamic path, swept clearance or a hardware rating.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_midpoint_search > /tmp/shelf-midpoint.json
cmp /tmp/shelf-midpoint.json docs/physical_ai/embodiment-shelf-clone-midpoint-search-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_midpoint_search.py
```

None of the six candidates passed. The −/+ base-yaw offsets each had 21 stock failures. The −/+ shoulder offsets had 6 and 13; the −/+ elbow offsets had 10 and 31. Both negative shoulder and negative elbow also exceeded 100 kPa at 52 samples, reaching 104.432 kPa. No travel, holding torque or displacement limit was exceeded. No path was selected.
