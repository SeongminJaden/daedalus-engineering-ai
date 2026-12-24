# Stock interference between saved servo knots

The short, nominal and long arms each have four valid achieved configurations and one rejected elbow command. This audit reuses the [hashed knot report](joint-demo-servo-stock.md) and evaluates ten evenly spaced interior positions on each of the three valid intervals. For interior index 1 through 10, joint position is the left achieved state plus index/11 times the difference between right and left achieved states. The first interval is stationary on all three designs; its ten interior occurrences reuse the exact endpoint CAD measurement. The other 60 occurrences evaluate newly placed solids.

| Forearm | Nonadjacent positive gaps | Adjacent positive gaps | Adjacent touching or unresolved | Adjacent material overlaps | Smallest moving-interval gap (mm) |
|---|---:|---:|---:|---:|---:|
| Short | 300 | 60 | 60 | 30 | 63.67699781 |
| Nominal | 300 | 60 | 60 | 30 | 63.67699776 |
| Long | 300 | 60 | 60 | 30 | 63.67699771 |

The smallest nonadjacent gap including stationary samples was 63.67635807 mm, between the base column and forearm. The wrist-roll and wrist-pitch stock solids overlapped at all 90 interior occurrences. The largest measured overlap was 85.2304611 mm³. These counts exclude the parent knots, which are carried separately in the report. All three rejected controls retain their command and rejection reason, with no achieved configuration, stock placement or connecting interval.

The six hollow stock solids, forward kinematics, model identities and CAD classifications come from the parent audit. Each interior record links both parent row IDs and a common pair ID for the same interval and fraction across designs. The source knots retain command and achieved joint arrays separately. The time field is the interpolated controller-clock time. Actual intermediate plant positions, swept clearance, joint hardware and physical fit remain unassessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_joint_demo_servo_stock_interiors
.venv/bin/python -m pytest -q tests/test_embodiment_joint_demo_servo_stock_interiors.py
```

The default command regenerates the parent CAD report from its retained states and checks its byte hash; it performs no servo simulation. To read an existing parent JSON instead, pass `--knot-report FILE`. The accepted parent SHA-256 is `c330055c44afb3f1fcc8921d16d31fc07deedfc8062055cb03c88033d4c28631`. The new output SHA-256 on the tested kernel is `78c1c8e1850c64664fd19fb16f56b767b49bcc267d8f91a55f81c97f131e8ac3`.
