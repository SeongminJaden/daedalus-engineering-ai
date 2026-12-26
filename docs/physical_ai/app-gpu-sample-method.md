# Summarizing manually captured APP GPU samples

The [sample summarizer](../../scripts/summarize_app_gpu_samples.py) accepts a private JSON record with a run ID, source SHA-256, device ID, monotonic run start and end times, expected sample interval, and ordered samples. Each sample has `t_s`, `device_used_mib`, and an optional `process_used_mib`. Times are seconds on the same clock. The active interval includes its start and excludes its end.

The report retains the median idle device usage, the observed active device and process peaks, the device delta and the largest active sampling gap including the run boundaries. It flags missing idle, active or post-run observations, incomplete process memory and gaps above twice the declared interval. Device deltas can include other processes. A sampled peak cannot establish the true peak between samples.

Use a separately authorized APP run and retain the original samples privately. The script does not collect telemetry, access a GPU, verify a run or authorize cloud resources.

```sh
.venv/bin/python -m scripts.summarize_app_gpu_samples PRIVATE_RECORD.json
.venv/bin/python -m pytest -q tests/test_app_gpu_samples.py
```


## Binding samples to a source scenario

The [comparison](../../scripts/compare_app_residency_samples.py) requires a source digest matching one of the pinned stress cases. It places the declared one- or two-copy model beside the sampled observations. It does not infer application overhead from their difference or verify the run.

```sh
.venv/bin/python -m scripts.compare_app_residency_samples PRIVATE_RECORD.json --copies 2
.venv/bin/python -m pytest -q tests/test_app_residency_samples.py
```


## Sampling phase sensitivity

The [synthetic aliasing study](app-sampling-alias-v1.json) enumerates integer-millisecond sampling phases for ideal rectangular memory spikes. A 30 ms spike is observed in 30% of phases at a 100 ms interval and 12% at a 250 ms interval. Real sampling jitter, allocation behavior and GPU instrumentation can differ. These are model results, not GPU measurements.

```sh
.venv/bin/python -m scripts.screen_app_sampling_alias
```


### Sampling jitter and dropout

The [synthetic jitter study](app-sampling-jitter-v1.json) evaluates a 30 ms memory pulse over 1,000 phases and seeds per condition. At 100 ms and 250 ms intervals, ideal sampling detects 318 and 131 pulses. With ±20 ms timestamp jitter and 20% independent dropout it detects 266 and 89. These are synthetic observations, not GPU or APP results. Reproduce with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_sampling_jitter`.


### Process lifetime and device memory

The [identity control](app-process-identity-control-v1.json) constructs equal 512 MiB device peaks with target peaks of 384 and 64 MiB. Matching both PID and lifetime token prevents attribution to a reused PID. Incomplete snapshots remain unknown. Run `.venv/bin/python -m scripts.compare_app_process_identity` for the synthetic control or pass a private snapshot record for review. No APP or GPU was measured.


### Clock alignment uncertainty

The [synthetic clock control](app-clock-control-v1.json) maps GPU timestamps between two synchronization anchors with declared uncertainty. A boundary sample is ambiguous, so the certain and possible mapped active sample peaks are 256 and 768 MiB. One sample lies outside the synchronization range. The model does not estimate true peak memory or establish APP execution. Run `.venv/bin/python -m scripts.screen_app_clock_alignment` for the control.


### Allocation lifetimes

The [synthetic lifetime control](app-allocation-control-v1.json) bounds overlapping live allocations using declared start and end intervals. Delaying an output changes the possible peak from 1,152 to 896 MiB while the sum stays fixed. This model excludes allocator caches, fragmentation and other processes. Run `.venv/bin/python -m scripts.screen_app_allocation_lifetimes` to reproduce it. No GPU measurement was made.


The [allocation model](app-allocation-control-v1.json) can screen declared lifetimes against a modeled budget. It distinguishes guaranteed excess, uncertain overlap and modeled fit. Pass a private JSON record containing `allocations` and `budget_mib` to `.venv/bin/python -m scripts.screen_app_allocation_lifetimes`. The result never authorizes execution.


### Source-bound allocation schedules

The [source allocation control](app-source-allocation-control-v1.json) checks declared geometry and texture allocations against a pinned synthetic source. Two copies overlap or run sequentially under a 150 MiB modeled budget. Missing or undersized source allocations are rejected. Run `.venv/bin/python -m scripts.screen_app_source_allocations` for the control or pass a private declared schedule. This model cannot establish actual GPU residency or authorize a run.


### Partial mip residency

The [mip control](app-mip-residency-control-v1.json) models dropping leading RGBA8 mip levels for a pinned synthetic source. Geometry remains fixed. Run `.venv/bin/python -m scripts.screen_app_mip_residency` or pass a source SHA-256 and first level. APP streaming support and visual quality remain unverified.


### Mip memory and image detail

The [joint control](app-mip-quality-control-v1.json) pairs modeled mip residency with encoded-RGB and signed-edge error at a fixed 1024-pixel image scale. The 512-pixel mip is upsampled for that comparison. This does not measure rendered perception, GPU memory or APP behavior. Reproduce with `OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_app_mip_quality`.


### Mip selection under explicit limits

The [modeled selector](app-mip-quality-choice-v1.json) chooses the lowest-memory mip meeting declared image-error limits. With 35 MiB and unit RGB/edge limits it selects level 2. At 30 MiB it abstains. Run `.venv/bin/python -m scripts.choose_app_mip_quality --budget-mib 35 --rgb-limit 1 --edge-limit 1`. No APP execution is authorized or measured.


### Four-case sample contrasts

The [factorial review](../../scripts/review_app_factorial_samples.py) compares declared sampled process peaks across the four pinned geometry/texture cases. It requires matching devices, copy counts, sampling intervals and durations, plus complete identity declarations. Missing cases leave the interaction unresolved. The [synthetic control](app-factorial-control-v1.json) demonstrates the arithmetic. No APP run is verified.

### Repeated factorial blocks

The [repeat review](../../scripts/review_app_factorial_repeats.py) retains
per-block contrasts and observed ranges under matching declared settings.
Incomplete blocks prevent range reporting. The [synthetic control](app-factorial-repeats-v1.json)
shows an interaction spanning 25 to 30 MiB. These ranges are not confidence
intervals and do not establish causal effects or APP execution.
