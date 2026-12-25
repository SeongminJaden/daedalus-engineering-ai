# Selecting forearm wall and contact duration together

This decision joins each prescribed-duration demand row to forearm stock mass by exact design identity and verifies the common posture. Six distinct combinations cover the 3.5 and 4.0 mm walls and 25, 50 and 100 ms strokes. Forearm-only masses are 0.31066 and 0.35190 kg respectively. Each candidate must pass all sampled joint-travel checks and inclusive limits for mass, peak force and absolute peak shoulder torque.

Both illustrative budgets cap reaction at 1.5 N. The mass-limited scenario allows 0.35 kg and uses the AK10 18 N·m rated output reference. The shoulder-limited scenario allows 0.36 kg and imposes an illustrative 4 N·m shoulder budget. Among eligible candidates the frontier minimizes mass, duration and shoulder demand. The selection prioritizes shortest duration, then lowest mass and shoulder torque, then candidate ID for exact ties. Failures and missing evidence remain visible.

Three of six pass the mass-limited budget. The 4.0 mm wall exceeds the mass cap at all durations. The frontier contains the 3.5 mm wall at 25 and 50 ms: 25 ms is faster with 5.160 N·m demand, while 50 ms requires 3.873 N·m. The 100 ms candidate matches the 50 ms torque and is slower. The selection is 3.5 mm at 25 ms.

Four of six pass the shoulder-limited budget. Both 25 ms candidates exceed the torque cap. The 3.5 mm wall at 50 ms is the sole frontier member and selection. Peak force is 1.08128 N throughout the comparison. The outcomes apply to the six prescribed motions with 17 samples each. Other actuator ratings, thermal duty, achieved tracking and hardware suitability remain unassessed.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_tcp_contact_choice`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_tcp_contact_choice.py`.
