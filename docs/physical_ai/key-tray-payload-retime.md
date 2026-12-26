# Retiming the loaded key-tray first mark

The [retimed replay](embodiment-key-tray-payload-retime-v1.json) stretches
the first mark from 20 to 32 ticks at 32 Hz. Both designs start at their
archived 200 g commissioned releases and execute the same frozen action
and IK endpoint with a known 225 g TCP load. Only the quintic timing
changes relative to the [payload step](key-tray-payload-step.md).

| Wall | Peak request | Clipped ticks | Peak stress | Error at old deadline | Error at new deadline |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4.0 mm | 3.997 N·m | 0/32 | 96.561 kPa | 3.726 mm | 0.181 mm |
| 4.1 mm | 4.055 N·m | 12/32 | 94.812 kPa | 3.726 mm | 0.293 mm |

The 4.0 mm wall meets the 4 N·m request cap but exceeds the 95 kPa
stress selection limit. The 4.1 mm wall meets the stress limit but clips.
Neither passes all gates. Both miss the original 3.125 s deadline and
meet the position screen at the revised 3.5 s deadline, including donor
commissioning time. The 4.1 mm terminal joint and speed diagnostics fail.
Independent commissioning at 225 g, the second mark and hardware remain
unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_key_tray_payload_retime
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_key_tray_payload_retime.py
```
