# Local bushing precision selection

The [precision selector](../../scripts/select_complex_bushing_precision.py)
tests 10-, 12-, 14- and 16-bit position rounding per bushing. It chooses
the lowest registered depth with no sampled clearance-sign changes, no
unresolved samples, unchanged welded topology and at most 5 µm affine
metric deviation. This 5 µm threshold is an exploratory local budget.
A node with no eligible depth retains its original positions.

The assembled GLB is checked again. In the [complex-workcell-001 control](complex-bushing-precision-choice-v1.json),
all 36 bushings select 12 bits. The maximum sampled metric change is
2.975 µm and no sampled sign changes remain. Sparse camera classes are
unchanged at the three nodes selected for the optional camera check.

The GLB still stores float32 positions. The source and candidate are
1,220,000 and 1,219,996 bytes, respectively. Their zlib level-9 streams
are 425,058 and 423,191 bytes. These are local compressed-stream sizes,
not a new GLB codec or a measured AeroPyle compression result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.select_complex_bushing_precision --camera
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.select_complex_bushing_precision --source complex-workcell-002.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_complex_bushing_precision_choice.py
```

The screen does not certify continuous fit, rendered detection or service
behavior. Candidate output is written only when an unused local path is
explicitly supplied with `--output`.
