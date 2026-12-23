# Hollow-stock contact on the carried arch routes

Both controllers reached all four Cartesian waypoints on both arm lengths at both origins. At every one of those 32 reached waypoint endpoints, the modeled base-column and forearm tube walls occupied common volume. The seed poses had positive separation for every tested pair. The evidence separates position accuracy at the TCP from interference in the arm stock. [Kinematic source](embodiment-arch-tcp-route-budget-v1.json) · [Stock measurements](embodiment-arch-route-stock-v1.json)

The evaluator reconstructs each arm from its design digest, including the 20 mm TCP extension. It checks the continuity of the archived joints and each achieved TCP position, places hollow rectangular link blanks using the recorded state’s forward kinematics, and measures distance and common volume using OpenCascade. It tests all ten pairs of links separated by at least one intervening link. The eight runs contain 94 seed or post-update state occurrences and 84 distinct design–pose combinations. Of 840 distinct pair measurements, 778 had positive separation and 62 had positive common material volume. All 62 intersections involved the base column and forearm. The largest common volume was 5,047.411 mm³.

These results use the modeled tube walls and cavities. They omit joints and adjacent bodies, mounts, tool solids, fixtures and deformation. Interpolated motion between samples remains unassessed. Results for an assembled robot depend on its actual component geometry.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_arch_route_stock`. The focused regression, `.venv/bin/python -m pytest -q tests/test_embodiment_arch_route_stock.py`, reconstructs the maximum-overlap witness and checks the source-state and pair roster.
