# Direction-conditioned annular indexing

The [offline benchmark](embodiment-annular-waypoint-policy-v1.json) uses an
authored analytic teacher for a signed 30-degree index around a ring.
Clockwise and counterclockwise requests share a tool position and fixture
center. Their next waypoints differ, so a point-goal displacement alone
cannot identify the requested action.

A two-coefficient policy fits radial and signed tangential features on
32 labels at 40 and 80 mm radii. A shifted index plate supplies 24 requests
at 60 and 100 mm. All pass the 4 mm geometric exclusions. The policy issues
the twelve 60 mm requests and abstains on all twelve 100 mm requests outside
its training radius range.

On the twelve common issued requests, the direction-conditioned error is
numerical zero. A scalar policy fitted to the same labels has 30.000 mm mean
error. The frozen kernel, trend and radial point-goal controls have
59.984, 60.000 and 60.000 mm mean error. Those controls use different
supervision and lack direction input. The scalar ablation isolates the
off-axis limitation under matched training data.

These are analytic command errors on distinct synthetic fixture groups using
the same authored teacher. The experiment does not measure IK feasibility,
tracking, torque, contact or hardware success. The outer-radius requests
remain unassessed by the conditioned policy.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_waypoint_policy > /tmp/annular-policy.json
cmp /tmp/annular-policy.json docs/physical_ai/embodiment-annular-waypoint-policy-v1.json
```
