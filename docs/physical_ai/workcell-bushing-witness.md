# Bushing clearance witnesses for declared returns

The [WEB reviewer](../../scripts/review_web_workcell_bushing_witness.py)
binds the declared motion receipt to a local GLB. The shared witness
evaluator checks the static geometry lineage and rejects animated bushing
deformation before measuring sampled affine clearance signs. It retains
both the animated receipt hashes and the derived static-view identity.

The [synthetic control](web-workcell-bushing-witness-control-v1.json)
records 864 changed signs across 36 bushings. At the selected plane and
tilt on bushing-0-0, the metric changes from +5.493 to −0.607 µm.
This is a sampled geometric witness, not a measured contact or a service
defect. Verify actual provenance and reproduction before reporting.

The APP reviewer can include the same local witness after declared
closed-session binding using `--bushing-witness`. It requires the private
APP bundle and cloud receipt. No cloud or service run is performed.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_web_workcell_bushing_witness
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_web_workcell_bushing_witness receipt.json candidate.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_app_workcell_quality_return BUNDLE.json RECEIPT.json CLOUD.json CANDIDATE.glb --plan-as-of ISO_TIMESTAMP --bushing-witness
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_web_workcell_bushing_witness.py tests/test_app_workcell_quality_return.py
```
