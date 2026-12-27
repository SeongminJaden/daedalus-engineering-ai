# A deeper forearm section for the grating holder

The [design record](embodiment-grating-deep-section-v1.json) evaluates one
hypothetical 40 × 90 × 3.5 mm hollow section on the same 150 g grating task.
The section increases installation height by 10 mm. The two donor postures
are transferred to the same revised assembly with unchanged joint frames.
They are not two independently redesigned arms.

| Endpoint measure | Revised design | Illustrative cap |
| --- | ---: | ---: |
| Assembly mass | 1.1882 kg | 1.2 kg |
| Stationary stress | 84.886 kPa | 92 kPa |
| Holding torque | 3.7163 N·m | 3.70 N·m |
| Minimum sampled nonadjacent stock gap | 55.569 mm | Positive |

The deeper section removes the sampled stress violation and exceeds the
holding-torque cap. The original donor stresses were 97.803 and 97.418 kPa.
The torque gate prevents motion forecasting. Installation space, mounting,
stock availability, changed-plant commissioning and achieved motion remain
unverified. No hardware measurement occurred.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_grating_deep_section
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_grating_deep_section.py
```
