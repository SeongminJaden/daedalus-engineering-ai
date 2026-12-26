# Light-guide entry with a revised forearm section

The [section transfer](../../projects/manipulator/embodiment_light_guide_midgauge_entry.py)
replays the sealed entry command on a 40 × 80 mm forearm with a 3.6 mm wall.
The 3.5 mm donor and the candidate share the donor's achieved release state,
world goal, drive, payload, clock and controller command. The candidate
rebuilds the section properties and plant mass.

| Simulated quantity | 3.5 mm donor | 3.6 mm candidate |
| --- | ---: | ---: |
| Mass | 1.16066 kg | 1.16897 kg |
| Peak requested torque | 3.43419 N·m | 3.45430 N·m |
| Peak stress | 92.9856 kPa | 91.1601 kPa |
| Terminal error | 0.50742 mm | 0.50750 mm |
| Minimum sampled stock gap | 51.7678 mm | 51.7678 mm |

The donor exceeds the 92 kPa cap. The candidate passes the registered
entry gates with 0.8399 kPa stress margin and no clipped commands. Its
achieved position, velocity and controller reference are retained for a
conditional handoff. Independent commissioning of the revised arm, the
witness move, optical performance and hardware behavior remain unassessed.
The [versioned trace](embodiment-light-guide-midgauge-entry-v1.json)
preserves the source identities and budget decisions.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_light_guide_midgauge_entry
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_light_guide_midgauge_entry.py
```
