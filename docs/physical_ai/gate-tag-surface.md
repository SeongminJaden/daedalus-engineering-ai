# Planar tag appearance diagnostics

The [surface sampler](../../scripts/sample_gate_tag_surface.py) projects a
64 × 64 grid onto the pinned planar tag, interpolates UVs and samples the
base-color image with repeat and bilinear filtering in encoded RGB. It checks
coverage, material factors and the maximum 16 × 16 patch error. Unsupported
transforms, animation, wrapping or magnification filters leave the result unresolved.
Minification and mip selection are outside this diagnostic.

| Synthetic control | Maximum patch MAE | Diagnostic |
| --- | ---: | --- |
| Identity | 0 | Pass |
| Triangle subdivision | 0.00038 | Pass |
| Blank texture | 167.711 | Fail |
| Changed UV | 127.130 | Fail |

The [control report](gate-tag-surface-controls-v1.json) shows that subdivision
can preserve sampled appearance while failing the stricter exact UV-pair
screen. This diagnostic does not override the full-scene preflight. It does
not measure rendering, lighting, continuous coverage or service behavior.
Review a fingerprint mismatch before interpreting it as damage.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.sample_gate_tag_surface
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_tag_surface.py
```
