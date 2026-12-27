# Drive and calibration selection under TCP scaling

The [paired record](embodiment-tcp-scale-drive-pair-v1.json) compares two
commissioned shoulder drives and two feedback treatments on the same 100 g
encoder task. Each drive starts from its own achieved release. The AK70
observations are reused from the [matched feedback study](tcp-scale-feedback.md).
Two AK80 trials use the same controller, clock, gates and sealed calibration.

| Drive | Feedback | Final error | Peak requested torque | Result |
| --- | --- | ---: | ---: | --- |
| AK80 | Uncorrected | 3.533 mm | 3.719118 N·m | Tracking and torque fail |
| AK70 | Uncorrected | 3.575 mm | 3.710631 N·m | Tracking and torque fail |
| AK80 | Calibrated | 0.419 mm | 3.706562 N·m | Torque fails |
| AK70 | Calibrated | 0.449 mm | 3.698814 N·m | 9/9 pass |

The 3.700 N·m limit leaves 0.001186 N·m on the passing candidate. Changing only
the drive or only the calibration from the AK80 uncorrected baseline does not
qualify a candidate. The joint choice is AK70 with calibrated feedback.

The record includes a retrospective fixed-order budget replay. Each slot
reserves 64 controller ticks. At a two-slot cap the joint order has examined
only the two uncorrected drives and has no passing choice. The joint choice
first appears at four slots. The single-factor searches exhaust their two
candidates. This is a replay of recorded evidence, with unequal numbers of
distinct candidates and no wall-time or prospective search advantage claim.

The task is reused, with noiseless scale distortion and ideal joint sensing.
Installed performance, independent holdouts and continuous stability remain
unverified.

```sh
.venv/bin/python -m projects.manipulator.embodiment_tcp_scale_drive_pair > /tmp/drive-pair.json
cmp /tmp/drive-pair.json docs/physical_ai/embodiment-tcp-scale-drive-pair-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_tcp_scale_drive_pair.py
```

The record SHA-256 is
`a30f78100b379f85ebc8dabf8ce1173dfd546bfd41012dc575774f9f5f1673e2`.
