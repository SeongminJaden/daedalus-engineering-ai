# AK80 forearm section selection on the drain task

The [paired record](embodiment-ak80-drain-section-pair-v1.json) compares two
registered AK80 arm sections on the previously studied drain-collar target.
The frozen radial policy, 100 g payload, limits and 64-tick deadline are
shared. Each arm starts from its own qualified commissioning release and
receives design-specific IK.

| Section | Mass | Peak requested torque | Peak stress | Final error |
| --- | ---: | ---: | ---: | ---: |
| 40 × 90 × 3.0 mm | 1.142203 kg | 3.249271 N·m | 78.728 kPa | 0.737005 mm |
| 40 × 90 × 3.5 mm | 1.188154 kg | 3.362559 N·m | 70.601 kPa | 0.736239 mm |

Both simulations pass all nine registered gates. Minimum mass among passing
designs selects 3.0 mm, saving 45.951 g. The 3.5 mm section reduces peak
stress by 8.127 kPa. The thicker design's earlier encoder outcome remains a
failure and the thinner design's earlier static withholding remains recorded.
A pass on this task does not establish joint multi-task feasibility.

The comparison reuses a synthetic task and has distinct achieved starts.
It does not measure contact, perception, hardware performance or a held-out
task family. The report preserves both full traces and the selection rule.

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak80_drain_section_pair > /tmp/ak80-pair.json
cmp /tmp/ak80-pair.json docs/physical_ai/embodiment-ak80-drain-section-pair-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_ak80_drain_section_pair.py
```

Report SHA-256 `8c26aea5b570495bdcb1673477348120bfe18d2016e39ba81c16354daed3a62c`.
