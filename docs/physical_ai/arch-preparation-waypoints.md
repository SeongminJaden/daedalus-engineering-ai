# Two preparation detours from the servo rest posture

For each forearm, the [straight preparation archive](embodiment-arch-residual-preparation-v1.json) supplies the common servo rest posture and the selected arch initialization. Each detour adds a single waypoint at the joint-space midpoint, changing only the shoulder and elbow. The two prescribed (shoulder, elbow) offsets are (+0.25, −0.25) and (−0.25, +0.25) rad. Both arms use both candidates. There is no search beyond these two.

Each leg has 16 equal intervals, sharing one waypoint. All 33 samples use the same 125 g stationary load, joint limits, 4 N·m holding limit, 100 kPa forearm stress cap, 0.5 µm displacement cap, and ten nonadjacent stock-pair checks as the 33-sample straight control. Exact endpoint records are reused. For every interior sample the report retains its joint state, loads, check results, minimum gap, failed pairs and a digest of the complete stock check.

A path qualifies only if all samples pass, including the rest state. Counts of failed interior samples describe these parameter grids; they do not measure elapsed time, physical distance or probability. A different preparation posture, release dynamics and continuous clearance remain unassessed.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_arch_preparation_waypoints`.
