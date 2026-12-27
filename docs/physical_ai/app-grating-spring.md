# APP candidate: helical grating-forearm counterbalance

The [local preflight](app-grating-spring-preflight-v1.json) builds a synthetic
23-turn wire helix from the [robust-rate design](grating-robust-rate.md).
The mesh contains 47,136 triangles. A fixed plane cuts 23 sections on each
side of the coil axis. Pitch error is below 0.001 µm and the maximum measured
section diameter error is 0.368 µm. The polygonal volume differs from the
analytic wire volume by 2.73%, within the illustrative 4% screen. A 22-turn
control fails the section-count screen.

The illustrative pitch is 1.1 times wire diameter. The mesh has capped cut
ends and no hooks. It does not model installed extension or spring strength.
This is a proposed APP geometry case, separate from the forearm tube and WEB
workcell. No host approval, billing, upload or APP execution is established.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_spring
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_spring --output NEW_SPRING.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_spring --measure RETURNED.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_audit_app_grating_spring.py
```

A returned mesh measurement alone does not bind a service receipt. Verify
identity, cloud closure, entitlement, price and explicit authorization before
any external test. No service result is recorded here.

## Declared return review

The [return reviewer](../../scripts/review_app_grating_spring.py) checks the
source and output hashes, declared APP receipt, and planned cloud closure.
A local draft is available for fewer matched sections when pitch, wire
 diameter and radial center remain within the local screens. The radial-center
screen allows 5 µm for the curved wire section. A section deficit alone does
not prove the cause. Synthetic controls do not establish service provenance.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_app_grating_spring BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00 --draft-issue
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_review_app_grating_spring.py
```

A separate pitch draft is available when all 23 sections remain on both sides,
the wire diameter and radial-center screens pass, and spacing changes by more
than the local 1 µm screen. A synthetic 1.15× pitch control exercises this
mechanism. It does not establish a product defect.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_app_grating_spring BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00 --draft-pitch
```

## Axial wire section control

The reviewer can draft a wire-section finding with `--draft-wire` when the local screens isolate a diameter change. The synthetic 0.97× section control preserves pitch, turn count and radial center. Axial section diameter is a geometric proxy and does not establish spring stiffness or an APP defect.

```sh
python -m scripts.review_app_grating_spring BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00 --draft-wire
```

## Radial section width control

The local screen also records radial section width on the fixed plane. The synthetic elliptical control scales only the radial section by 0.95 while retaining axial width and pitch. The `--draft-radial` option isolates this mechanism after declared receipt and cloud closure checks. The measured width is a section proxy, not a stiffness measurement.

```sh
python -m scripts.review_app_grating_spring BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00 --draft-radial
```
