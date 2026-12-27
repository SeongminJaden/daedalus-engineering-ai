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
