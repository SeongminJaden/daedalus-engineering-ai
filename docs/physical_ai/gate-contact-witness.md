# Gate contact witness

![Four top-view samples of a moving gate and a synthetic obstruction](gate-contact-witness.svg)

The [renderer](../../scripts/render_gate_contact_evidence.py) draws the
registered synthetic obstruction and gate in the same X/Z scale at four
sampled times. The labels come from triangle-versus-solid tests in three
dimensions. The top view omits the vertical coordinate and surrounding
workcell. It is a local detail view, not an AeroPyle screenshot.

The [numeric witness](gate-contact-witness-v1.json) preserves the source and
control hashes, projected corners and sample results. At 0.160 s the
sample has no surface hit. At 0.165 s the sample has a hit. These observations
do not establish the exact continuous contact onset or penetration depth.

This witness can support a reproducible manual report if a verified service
return exhibits the same failure. The current artifact is a synthetic control.
No service defect, upload or APP result is claimed.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.render_gate_contact_evidence > /tmp/gate-contact-witness.svg
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.render_gate_contact_evidence --frames
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_contact_evidence_render.py
```
