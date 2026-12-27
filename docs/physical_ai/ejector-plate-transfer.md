# Ejector-plate paired design transfer

The [study](../../projects/manipulator/embodiment_ejector_plate_transfer.py)
registers a 3 × 3 plate of inspection datums at 30 mm pitch in the arm
base frame. Geometry and exclusion checks select the first eligible datum
before either policy is queried. The protocol includes earlier fixture
and command-test requests in its exclusion bank.

Five of nine datums passed screening. The selected datum was
(427, 139, 12) mm, 28.723 mm from the nearest historical goal and
60.548 mm from the nearest training goal. Both design-specific yaw
releases were reused at 150 g and 64 ticks.

| Wall | Peak torque | Peak stress | Terminal error | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| 3.59 mm | 3.524190 N·m | 87.762880 kPa | 0.310719 mm | 42.131286 mm |
| 3.61 mm | 3.528238 N·m | 87.418608 kPa | 0.310716 mm | 42.131291 mm |

Both simulations passed the registered gates with zero clipped commands.
The frozen and combined policies issued the same calibration-cube command
for each design. The four policy/design cells therefore share two unique
plant runs. The combined fallback was not exercised and no adaptation
benefit is established.

The [execution report](embodiment-ejector-plate-transfer-v1.json) retains
the registration, policy actions, trace hashes and deduplication keys.
These are synthetic dynamic simulations. The releases are shared with
the development grid, and physical hardware and full-batch duty remain
unverified.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_ejector_plate_transfer`.
