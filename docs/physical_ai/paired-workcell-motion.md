# Paired workcell motion review

The [local reviewer](../../scripts/review_paired_workcell_motion.py) binds a manually supplied WEB return and an APP return to the same source, declared build and settings. APP review additionally checks the declared closed cloud session and its plan. Distinct run IDs are required.

The reviewer pairs source-relative translation errors, their worst times, and sampled camera-centroid errors on the same exposure grid. It also compares minimum pin separation and relative translation error under the translated source-box model. Equal minimum gaps can conceal different motion timing. The box model does not establish contact. Missing samples stay unresolved. A difference cannot establish that the track caused it. Receipts, service provenance, cloud invoices and actual execution are not independently authenticated.

The synthetic control compares the source with a frozen-motion copy. It is not a WEB or APP result. No upload or cloud action is performed.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.review_paired_workcell_motion WEB.json WEB.glb APP_BUNDLE.json APP.json CLOUD.json APP.glb --plan-as-of 2026-12-27T12:00:00+09:00
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_review_paired_workcell_motion.py
```
