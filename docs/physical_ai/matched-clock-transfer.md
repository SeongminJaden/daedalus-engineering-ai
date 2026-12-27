# Matched-clock task transfer

The [study](../../projects/manipulator/embodiment_matched_clock_transfer.py)
adds the missing 64-tick original-reset indicator execution for the 3.66 mm
arm. It begins at that arm's own commissioned release, with the registered
policy, payload and limits. The previous 48-tick execution remains preserved
in its original record. At 32 Hz, the matched duration is 2.00 s.

The [archived trial](embodiment-matched-clock-transfer-v1.json) reports
3.570573 N·m requested torque, 90.73036 kPa peak modeled stress,
0.144123 mm tracking error, and 51.758237 mm minimum sampled gap.
No clipping was recorded. The trial retains its protocol and trace hashes.

| Frozen selection context | Selected wall | Relay result |
| --- | --- | --- |
| Registered limits | 3.60 mm | Eligible |
| 91.7 kPa and 3.59 N·m caps | 3.66 mm | Ineligible, torque exceeds cap by 0.008839 N·m |
| 91.7 kPa and 3.57 N·m caps | None | Abstained |

Selections are sealed from development evidence before relay records are
read. Matching duration removes one confound. Reset and fixture both change
between tasks, so their effects cannot be attributed separately. Full-batch
duty and hardware performance remain unknown. This is a simulated policy
execution, with no training or physical measurement.

Reproduce from the repository root with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_matched_clock_transfer`.
The focused regression is `tests/test_embodiment_matched_clock_transfer.py`.
