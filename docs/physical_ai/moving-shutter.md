# Moving inspection shutter

The [synthetic fixture](../../scripts/study_workcell_moving_shutter.py)
adds a translating inspection shutter to the animated high-detail workcell.
The pin tracks are unchanged. The shutter moves across the elevated camera's
view and is compared with a parked shutter and an omission control.

At 0.25 s the moving shutter blocks none of the 25 sampled elevated-view
rays, while the parked shutter blocks all 25. At 0.50 s the moving shutter
blocks all 25 previously visible rays. The original camera has no additional
blocked rays at the five sampled times. Some target rays miss the target or
are already blocked by the workcell.

The [local measurements](moving-shutter-v1.json) use sparse projected rays
and opaque triangles. They do not establish rendered detection, continuous
visibility or physical shutter clearance. The [input plan](moving-shutter-plan-v1.json)
found no match in the archived WEB sources checked. Live jobs, quote,
balance and service support remain unverified. No upload or APP run occurred.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_moving_shutter
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_moving_shutter --plan
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_moving_shutter --output NEW_FILE.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_moving_shutter.py
```
