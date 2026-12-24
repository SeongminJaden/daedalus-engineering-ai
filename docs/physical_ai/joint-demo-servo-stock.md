# Stock interference at achieved joint-demo servo knots

Across twelve achieved configurations, **all 120 nonadjacent stock pairs had positive gaps**. The smallest was 63.67635807 mm between base column and forearm. Each design reached this value at the initial pose. The wrist-roll and wrist-pitch stock solids intersected at all twelve knots. The CAD results therefore retain adjacent interference even where a TCP goal passed.

| Forearm | Achieved knots | 1 mm TCP passes | Nonadjacent positive gaps | Adjacent overlap / touch or unresolved / positive gap |
|---|---:|---:|---:|---:|
| Short | 4 | 0 | 40 | 4 / 8 / 8 |
| Nominal | 4 | 2 | 40 | 4 / 8 / 8 |
| Long | 4 | 0 | 40 | 4 / 8 / 8 |

The offline input is an exact projection of the [servo study](joint-demo-servo.md) report. The evaluator preserves the original source, trajectory, pair and design identities. Each row carries both the input joint command and the achieved state; only the achieved state places the CAD solids. The rejected fifth elbow command on each arm has no achieved pose or CAD result. The compact input is stored in the evaluator for reproduction without another simulation.

Each pose places the six hollow link-stock solids at its forward-kinematic transforms. OpenCascade measures common volume and closest distance for all fifteen unordered pairs. Five pairs share an assembly joint. Common volume greater than 0.000001 mm³ counts as positive material overlap. Otherwise distance greater than 0.000001 mm counts as a positive gap; remaining cases are classified as touching or unresolved. Complete pair measurements are available in the JSON output.

Reproduce from the repository root:

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_servo_stock
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_servo_stock.py
```

For an independent source check, pass the saved published servo JSON via `--servo-report FILE`. The evaluator verifies its byte hash and the hash of the extracted fields before opening the CAD kernel. Source report SHA-256 is `32b220435b5d9ac49515af92788528f1c9d328b46f416f32872c29d362433f29`; compact input SHA-256 is `f7e6f1b7023b9a5a4b3c5f198c53d559eb0eba01c429c49976e434c2495aded6`. The audit output SHA-256 on the tested kernel is `c330055c44afb3f1fcc8921d16d31fc07deedfc8062055cb03c88033d4c28631`.

The audit covers four controller timestamps per arm, including initialization. Intervening plant steps and swept motion were not checked. Stock geometry omits joint and mount hardware, cables, fixtures and their intended mating relationships. An adjacent stock intersection is evidence about the modeled solids; physical assembly interference remains unassessed.
