# Key-tray payload decision

The [decision archive](embodiment-key-tray-payload-decision-v1.json)
crosses three wall gauges with 20- and 32-tick first marks. It checks
the pinned design, release and policy lineage and deduplicates repeated
controls. Eligible options are ranked by assembly mass, then duration.

| Requirement | Eligible | Failed | Unobserved |
| --- | ---: | ---: | ---: |
| 200 g | 2 | 0 | 4 |
| 225 g load step after 200 g commissioning | 0 | 5 | 1 |
| Both loads with one design and schedule | 0 | 5 | 1 |
| Independent commissioning at 225 g | 0 | 0 | 6 |

For 200 g the selector chooses 4.0 mm / 20 ticks. It abstains for the
other requirements. The 4.05 mm / 20-tick load step has no observation.
The 1.33 kg, 4 N·m, 95 kPa and 3.5 s limits include commissioning and
first-mark evidence only. No complete task or hardware eligibility is
established. Independent 225 g commissioning is unassessed for every option.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_payload_decision
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_payload_decision.py
```
