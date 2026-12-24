# Shelf commands from a frozen policy and from authored goals

Compare two high-level command sources: the frozen rotation-augmented XYZ clone and the authored shelf goals sent directly to IK. Both executions use the same deterministic fold planner, 32 Hz low-level feedback, 256 Hz rigid plant, 125 g payload, 3 / 7.5 / 12 s deadlines and physical screens. The short-arm comparison starts from the same prescribed joint state, then each method carries its own achieved state. Later waypoint differences therefore compare complete branches. Source hashes, design/task/record IDs, held-out split, physical limits, clocks and continuity of the authored branch are checked before computing differences.

The short arm defines both initialization protocols. Its three executions for each command method are stored once and referenced twice. The nominal common-joint-start clone abstained; both successors were blocked. In the nominal matched-TCP branch the clone attempted the first site and failed, so neither successor was executed. The matched sources contain no equivalent nominal-arm authored fold execution; those comparisons and differences remain unassessed. The evidence table counts seven distinct executed legs.

| Deadline | Frozen-clone goal error (mm) | Authored-command goal error (mm) | Frozen minus authored (µm) |
|---|---:|---:|---:|
| 3 s | 0.820685 | 0.823672 | −2.987 |
| 7.5 s | 0.654048 | 0.651515 | +2.533 |
| 12 s | 0.598892 | 0.596239 | +2.653 |

Both short branches passed all three sampled screens. Absolute per-leg differences were at most 0.000025 N·m for peak requested torque, 0.146 Pa for stress and 0.000521 mm for minimum sampled stock gap. These small modeled differences on one reused shelf task establish neither general policy superiority nor hardware performance.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_command_comparison > /tmp/shelf-commands.json
cmp /tmp/shelf-commands.json docs/physical_ai/embodiment-shelf-command-comparison-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_command_comparison.py
```
