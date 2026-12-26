# Desktop preflight for the animated workcell

The [local preflight](../../scripts/preflight_app_workcell_motion.py)
compares the pinned animated workcell with its static source. It verifies
both GLB hashes, the unchanged scene geometry, the translation channel
contract and the published input reference limits. Archived WEB source
matches are recorded separately and do not establish live novelty.

| Local input | GLB bytes | Triangles | Additional animation accessor bytes |
| --- | ---: | ---: | ---: |
| Static | 3,344,668 | 499,146 | 0 |
| Animated | 3,345,576 | 499,146 | 140 |

Both have a hypothetical 3,406,976-byte packed mesh and full-mip texture
payload before animation. The 140 animation bytes are counted once per
unique additional accessor. Neither figure measures runtime VRAM, application
allocation or cloud cost.

The [record](app-workcell-motion-preflight-v1.json) establishes local
identity and input screening only. Host approval, device eligibility, billing,
live balance and a bounded cloud session remain unverified. No APP run,
cloud resource or upload was started.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.preflight_app_workcell_motion
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_app_workcell_motion_preflight.py
```
