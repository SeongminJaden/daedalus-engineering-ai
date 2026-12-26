# Packed workcell animation accessor check

The [local reader](../../scripts/check_packed_workcell_animation.py) uses
pygltflib 1.16.5 to read the source and packed GLBs and run its provisional
validation checks. It compares both translation tracks, including keyframe
times and values, then evaluates linear interpolation at nine clip times.

Both pins retain five keyframes and 30 mm of travel. The sampled translation
difference is zero. The [report](packed-workcell-animation-v1.json) identifies
both GLBs and the reader version.

This check does not render frames or test animation playback in GRENETA.
The library's provisional validator does not establish full glTF extension
conformance. WEB and APP compatibility remain unverified.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.check_packed_workcell_animation
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_packed_workcell_animation.py
```
