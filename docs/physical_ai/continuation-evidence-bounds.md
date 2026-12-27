# Necessary conditions for continuation selection

The [evidence screen](embodiment-continuation-evidence-bounds-v1.json) uses the [paired episode panel](continuation-episode-panel.md) and the fixed historical registration. A prefix peak is a lower bound on the full-route peak when the same prefix is retained. The 3.59 mm arm already reaches 91.782288 kPa in that prefix, above the 91.5 kPa cap. Changing the final clock cannot remove this violation.

The 3.61 mm arm passes the observed micrometer route at 72 and 80 ticks. The fixed locator goal is 14.422205 mm from an archived historical point, below the 20 mm rule. This witness applies to all six design/clock choices only while the goal, history and rule remain unchanged. No additional dynamics run can make that fixed registration eligible. Only one locator registration was attempted and no locator physical outcome was measured.

Changing the historical bank invalidates the shared witness. Missing prefix evidence remains unknown. These are conditional protocol decisions, not a proof of physical infeasibility or independent transfer.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_continuation_evidence_bounds
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_continuation_evidence_bounds.py
```
