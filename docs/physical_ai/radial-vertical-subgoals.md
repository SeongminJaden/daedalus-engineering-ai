# Equal supported subgoals for a frozen radial policy

The outer adapter takes each registered displacement and selects the smallest positive integer up to 12 for which length divided by that integer lies within the frozen radial model’s inclusive training-radius bounds. It places subgoals at equal fractions along the base-frame segment and uses the exact registered endpoint as the last target. This avoids the short remainder that greedy maximum-length steps can leave. An already attained point needs zero commands. When no count is admissible, composition stops.

At each query the tool input is the previous emitted Cartesian command, starting at the ideal registered reference point. The unmodified policy applies its own support gate and fitted gain. A refusal blocks the suffix. A final command must equal the registered endpoint exactly before the next segment starts. The adapter never replaces an emitted command with the requested position. Direct requests remain available as controls.

Each of the two held-out vertical-approach placements has two 50 mm segments. All four direct requests abstained. Each segment composed three 16.666667 mm commands, about 1.025139 mm inside the upper training bound. All four resulting command endpoints matched exactly. The two placements share a template and displacement directions. Subgoal generation is authored, while the gain is the unchanged terrace/dogleg fit. There was no teacher substitution or retraining.

The recorded timestamps interpolate the registered 0.7 s waypoint intervals and describe reference timing only. The demos supply no verified achieved short-arm starting state, and the 0.7 s intervals do not fall on whole ticks of the archived 32 Hz arch controller. This study evaluates static command composition. Achieved tracking, timing, actuator demand, structural loads and clearance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_radial_vertical_subgoals`.
