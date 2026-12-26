# Per-bushing clearance witnesses

The [witness reviewer](../../scripts/witness_complex_pin_clearance.py)
compares a self-contained static workcell GLB against one pinned source.
At five source-depth planes it evaluates the registered rigid-pin tilt and
azimuth grid. Each bushing records sign changes, unresolved samples, the
maximum metric difference and a representative sign-change witness.

The [12-bit synthetic control](complex-pin-clearance-witness-v1.json) on
complex-workcell-002 has 864 sign changes among 3,060 resolved samples across
36 bushings. For bushing-0-0 at depth fraction 0.1, tilt 0.05° and azimuth
90°, the affine metric changes from +5.493 to −0.607 µm. These values
preserve intersection signs in the transformed ellipse metric and are not
world-space penetration depths.

The three most affected nodes receive a sparse camera comparison. The nine
node/view combinations in this control show no visibility-class changes.
This does not establish rendered image fidelity or detector performance.
No service output was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.witness_complex_pin_clearance
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.witness_complex_pin_clearance complex-workcell-002.glb RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.witness_complex_pin_clearance complex-workcell-002.glb RETURN.glb --no-camera
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_complex_pin_clearance_witness.py
```

The reviewer is local and does not authenticate a service receipt or
authorize an upload. Missing sections remain unresolved. Continuous fit,
contact mechanics and service behavior remain unverified.
