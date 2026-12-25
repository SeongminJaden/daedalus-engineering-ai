# Vertical-approach support check on the arch-selected design

The two-origin decision fixes the short arm and frozen radial model before this analysis. The task manifest registers two held-out placements of the same vertical-approach template. Their base-frame trajectories are independently authored from the arch selection tasks and the terrace/dogleg training samples. Both placements follow the same 50 mm displacement along negative base Y from time zero to 0.7 s. Their repetition gives one displacement pattern.

This static evaluation uses the first documented point as an ideal tool observation and the next point as the goal. It queries the original frozen radial rule with no fitting, command subdivision or fallback. The upper observed training radius is 17.691806 mm. Both 50 mm requests abstain by 32.308194 mm. The final waypoint in each episode remains blocked. The result applies to the selected design by provenance; this position-displacement gate alone has no design-specific input.

As a separate conditional control, use the arch decision's 1 mm tracking limit as an illustrative ball around the reference start. If the achieved starting TCP were anywhere in this ball, the triangle inequality bounds its first requested displacement between 49 and 51 mm. At least 31.308194 mm of separation from radial support remains. An achieved handoff within this ball has not been demonstrated. Tracking, execution time, torque, beam response and stock clearance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_preflight`.
