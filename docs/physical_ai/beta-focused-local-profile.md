# Local verification cost for the current beta cases

The [focused profile](beta-focused-local-profile-v1.json) measures the WEB
shared-pixel seating control and APP helix preflight in separate CPU processes.
On the recorded arm64 Darwin host, the WEB check took 3.43 s with 306.6 MiB
peak process RSS. The APP check took 1.28 s with 166.6 MiB peak RSS. Each ran
once. Wall time includes the check's imports and source loading, while RSS is
the process high-water mark. Results vary by host and cache state.

These figures describe local preparation only. They do not estimate service
latency, GPU memory, cloud cost or AeroPyle credits. No service was run.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.profile_beta_local_checks --focus
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_profile_beta_local_checks.py
```
