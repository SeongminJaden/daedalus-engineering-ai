# Motion and camera quality of a local workcell GLB

The [reviewer](../../scripts/review_workcell_motion_camera_quality.py) combines the existing motion and bushing geometry checks with fixed-ray camera comparisons of two pins in two views at 0.375 and 0.5 s. The camera gate requires visible source samples, no lost or gained cells, and paired depth error at most 0.1 mm. Missing evidence remains unresolved. The threshold is illustrative.

The [control archive](complex-workcell-motion-camera-quality-v1.json) records source, 12-bit and 14-bit rounding, and frozen-motion controls. The source and 14-bit controls pass. The 12-bit control fails geometry despite preserved sampled camera ownership. The frozen control fails motion and loses visible cells. The results concern sampled rays and registered motion, and do not establish full-scene fidelity or rendered detection performance.

Run the synthetic controls or review one local GLB of at most 256 MiB.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_motion_camera_quality
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_motion_camera_quality /path/to/candidate.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_motion_camera_quality.py
```

No service return was evaluated. The report records local synthetic controls and does not establish APP or WEB performance.
