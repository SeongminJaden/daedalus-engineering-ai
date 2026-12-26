# Local gate-scene decode and payload comparison

The [benchmark](../../scripts/benchmark_gate_scene_decode.py) compares the
pinned parent 002 with the synchronized gate candidate. Three serial runs
per source alternate order. Each worker hashes the GLB, inspects metadata,
decodes meshes and computes world bounds. Elapsed time excludes imports and
source generation. Peak process RSS includes imports.

| Source | Nodes | Triangles | Median local time | Max process RSS |
| --- | ---: | ---: | ---: | ---: |
| Parent | 147 | 499,146 | 42.95 ms | 110.77 MiB |
| Gate | 151 | 499,194 | 54.45 ms | 110.55 MiB |

The [recorded run](gate-scene-decode-v1.json) is an arm64 Darwin CPU
observation. Timing and RSS vary between runs. The hypothetical packed
accessor plus RGBA8 full-mip payload is 3,406,976 bytes for the parent and
3,407,936 bytes for the gate. It excludes allocator, driver and application
overhead. Neither the payload estimate nor CPU RSS establishes APP GPU fit,
service performance, cloud cost or eligibility. No cloud resource was used.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.benchmark_gate_scene_decode --repeats 3 --timeout 30
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_scene_decode.py
```
