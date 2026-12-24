# Extending only the final shelf deadline

The [third-leg trial](embodiment-shelf-third-retime-v1.json) fixes both predecessors of the [three-site control](shelf-third-handoff.md). The first goal stays at 3 s and the second at 7.5 s. The direct branch remains blocked after site one. Only the folded third reference is replayed: both rest-to-rest quintics are 50% longer, moving the via and endpoint from 36/96 to 54/144 local controller ticks. The final absolute deadline becomes 12 s. The experiment retains the achieved state at 10.5 s for the original deadline comparison.

The third leg uses the exact previous joint position, nonzero velocity, command reference, wrist-fold waypoint and endpoint IK knots. Source hashes and reference values at shared path fractions are verified before replay. The known 125 g TCP point load, 32 Hz controller, 256 Hz rigid plant, gains 36/12, ±4 N·m clamp, 1 mm endpoint criterion, 100 kPa stress, 0.5 µm displacement and sampled nonadjacent stock checks are fixed. The compact archive retains reconstructed load witnesses, state and stock hashes, failures, and the applied squared torque integral. This exploratory change follows an observed failure on a reused synthetic route. It does not qualify a real actuator, certify swept clearance, or establish a minimum duration.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_third_retime > /tmp/shelf-third-retime.json
cmp /tmp/shelf-third-retime.json docs/physical_ai/embodiment-shelf-third-retime-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_third_retime.py
```

The first two checkpoint errors remained 0.824 and 0.652 mm. At 10.5 s the original schedule missed the third goal by 1.438 mm and the slower schedule was still 104.084 mm from it. At 12 s the slower schedule reached 0.596 mm, meeting the 1 mm criterion. Integrated squared applied torque rose from 39.527 to 59.279 N²·m²·s. Peak requested torque rose from 3.488 to 3.490 N·m, with zero clips on both schedules. Peak modeled stress rose from 96.772 to 96.970 kPa and displacement from 0.320 to 0.321 µm. The smallest stock gap across the slower schedule’s 1,450 sampled pair checks was 52.682 mm.
