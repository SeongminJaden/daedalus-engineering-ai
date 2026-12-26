# Midwall key-tray payload candidate

The [candidate replay](embodiment-key-tray-midwall-payload-v1.json)
tests one hypothetical 4.05 mm wall between the 4.0 and 4.1 mm controls.
The candidate independently completes 64 movement and 16 hold ticks at
200 g. Its achieved state initializes a 32-tick first mark at 225 g.
The Cartesian command is the archived shared command, retargeted with
the candidate's own IK. No new policy query is claimed.

| Wall | Peak request | Peak stress | Clipped ticks | Final error |
| --- | ---: | ---: | ---: | ---: |
| 4.0 mm | 3.997 N·m | 96.561 kPa | 0/32 | 0.181 mm |
| 4.05 mm | 4.016 N·m | 95.702 kPa | 9/32 | 0.066 mm |
| 4.1 mm | 4.055 N·m | 94.812 kPa | 12/32 | 0.293 mm |

The midpoint fails both the 4 N·m request and 95 kPa stress selection
limits. The 4.0 mm control fails stress and 4.1 mm fails torque.
The candidate assembly mass is 1.315981 kg. No tested design qualifies.
The wall is hypothetical. Manufacturing tolerance, commissioning at 225 g,
the second mark and hardware remain unassessed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_key_tray_midwall_payload
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_key_tray_midwall_payload.py
```
