# Frozen design choices at a grating holder

The [fixture record](embodiment-grating-holder-transfer-v1.json) evaluates a
new synthetic four-corner bolt pattern on a vertical frame. The first jointly
admitted corner was (460, 145, 135) mm in the arm base frame. Its nearest
historical and training goals were 35.567 and 92.488 mm away, respectively.
The corner was selected before policy inference, with no replacement.

Both designs reached an inverse-kinematics solution from their own archived
high-datum state. The load forecast withheld both commands.

| Forearm wall | Forecast stress above cap | Forecast torque above cap |
| --- | ---: | ---: |
| 3.59 mm | 6.871 kPa | 0.014614 N·m |
| 3.61 mm | 6.482 kPa | 0.018721 N·m |

No plant motion ran. Three previously frozen budget choices therefore have
unassessed target outcomes. The fourth budget retained its earlier abstention.
The target-only oracle and mass regret remain unknown. This screen has no
physical bolt engagement, contact or optical measurement.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_holder_transfer
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_holder_transfer.py
```
