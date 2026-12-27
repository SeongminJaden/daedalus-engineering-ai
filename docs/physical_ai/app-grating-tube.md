# APP candidate: grating forearm hollow section

The [local preflight](app-grating-tube-preflight-v1.json) tessellates the
registered 40 × 90 × 3.5 mm hollow forearm section into a single synthetic
GLB. Its 32,768 triangles lie on planar faces. The source volume comes from
the analytic hollow section. The local screen checks the frame, connected
components, closure, winding, volume and four wall distances at three
cross-sections. The illustrative wall tolerance is 0.1 mm and the volume
error limit is 0.5%.

The candidate is independent of the WEB workcell. Its purpose is to test
whether simplification preserves the cavity and wall thickness used in
robot structural analysis. It is a procedural mesh of the analytic section,
not a manufacturing B-rep or full assembly. A passing local screen does not
establish APP memory fit, eligibility, pricing or a service result.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_tube
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_tube --output NEW_FOREARM.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_tube --measure RETURNED.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_tube --review BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_app_grating_tube --review BUNDLE.json RECEIPT.json CLOUD.json RETURNED.glb --plan-as-of YYYY-MM-DDTHH:MM:SS+09:00 --draft-issue
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_audit_app_grating_tube.py
```

The review requires declared closed cloud-session evidence and matching input
and output hashes. It does not authenticate service execution. Host approval,
eligible cloud hardware, current pricing and explicit user authorization are
required before any APP launch.

The optional draft identifies the thinnest measured wall only when a bound
return remains closed, consistently wound, connected and in the source frame.
An open surface or an unbound return produces no wall-loss draft. The draft
retains the declared cloud run and settings hashes. It is local evidence for
review, and does not establish a service defect or submit a report.
