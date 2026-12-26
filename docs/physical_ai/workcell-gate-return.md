# Gate return review

The [return reviewer](../../scripts/review_workcell_gate_return.py) reads
the named gate and pallet geometry and their rigid root animations from a
supplied GLB. It compares 201 sampled poses against the synchronized
[gate source](workcell-gate-transfer.md). It records oriented-box axis gaps,
gate angle and origin errors, pallet translation error and local bounds error.

The [synthetic controls](workcell-gate-return-controls-v1.json) recover zero
overlaps for the identity and 13 changed overlap samples for the delayed
gate. The delayed control's worst sampled axis gap is −9.893 mm. These
controls are local and have no service provenance.

A WEB receipt must bind the source, output, settings and run. APP review also
requires declared closed-cloud evidence and a reviewed plan. The reviewer
rejects unsupported transforms and interpolation. The oriented bounds are
conservative for non-box geometry. Overlap does not prove mesh contact,
and samples do not establish continuous clearance or physical performance.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gate_return
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gate_return PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_gate_return PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
```
