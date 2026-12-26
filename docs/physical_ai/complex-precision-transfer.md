# Precision rule transfer to the second workcell

The [transfer study](../../scripts/evaluate_bushing_precision_transfer.py)
pins the 001 precision rule and applies it unchanged to
complex-workcell-002. It compares the selected candidate with uniform
12-bit rounding. The source was already inspected during earlier clearance
studies, so this is a cross-source check rather than blind generalization.

The [local archive](complex-precision-transfer-v1.json) selects 14 bits
for all 36 bushings. Uniform 12-bit rounding changes 864 sampled clearance
signs and is ineligible on all 36 nodes. The selected candidate has no
sampled sign changes or unresolved samples and a maximum affine metric
difference of 1.608 µm.

| Local representation | GLB bytes | zlib level-9 bytes |
| --- | ---: | ---: |
| Source | 3,344,668 | 1,357,550 |
| Selected | 3,344,664 | 1,349,840 |
| Uniform 12-bit | 3,344,664 | 1,318,880 |

Sparse camera comparisons at three nodes show no visibility-class changes
for either candidate. Maximum paired visible-depth error is 0.0125 mm
for the selected candidate and 0.0638 mm for uniform 12-bit rounding.
The GLBs retain float32 positions. These are local zlib stream sizes, with
no measured service compression, rendered detection or continuous fit.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.evaluate_bushing_precision_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_complex_precision_transfer.py
```
