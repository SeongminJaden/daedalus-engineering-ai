# Local workcell decode resources

The [isolated benchmark](../../scripts/measure_workcell_local_resources.py)
checks pinned GLB bytes and metadata, decodes the scene with Trimesh and
transforms each geometry instance's vertices to compute world bounds.
Three serial runs per source produced the [recorded measurements](workcell-local-resources-v1.json).

| Source | Triangles | Median elapsed | Maximum process peak RSS |
| --- | --- | --- | --- |
| 001 | 167,370 | 24.7 ms | 90.7 MiB |
| 002 | 499,146 | 46.7 ms | 110.5 MiB |

These are local CPU observations on an arm64 Darwin host. Elapsed time
excludes imports and includes file reading, hashing, metadata inspection,
mesh decoding and bounds. Process peak RSS includes imports. The two
sources have the same 147 geometry nodes and world bounds. Timing and RSS
can vary between runs. Textures are not fully decoded by this benchmark.

For WEB, the archived parent matches job 400, and 002 already has a recorded
draft 731 without a usable quote. Neither should be resubmitted on this
evidence. The source-only comparison does not establish optimizer results.
For APP, these CPU measurements do not estimate GPU allocation, runtime,
eligibility or cloud cost. No desktop or cloud session was launched.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.measure_workcell_local_resources --repeats 3 --timeout 25
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_local_resources.py
```
