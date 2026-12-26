# Summarizing manually captured APP GPU samples

The [sample summarizer](../../scripts/summarize_app_gpu_samples.py) accepts a private JSON record with a run ID, source SHA-256, device ID, monotonic run start and end times, expected sample interval, and ordered samples. Each sample has `t_s`, `device_used_mib`, and an optional `process_used_mib`. Times are seconds on the same clock. The active interval includes its start and excludes its end.

The report retains the median idle device usage, the observed active device and process peaks, the device delta and the largest active sampling gap including the run boundaries. It flags missing idle, active or post-run observations, incomplete process memory and gaps above twice the declared interval. Device deltas can include other processes. A sampled peak cannot establish the true peak between samples.

Use a separately authorized APP run and retain the original samples privately. The script does not collect telemetry, access a GPU, verify a run or authorize cloud resources.

```sh
.venv/bin/python -m scripts.summarize_app_gpu_samples PRIVATE_RECORD.json
.venv/bin/python -m pytest -q tests/test_app_gpu_samples.py
```
