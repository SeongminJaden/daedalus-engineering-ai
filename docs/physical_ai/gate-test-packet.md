# Local gate test packet

The [packet builder](../../scripts/prepare_gate_test_packet.py) writes one
pinned synthetic GLB and a local manifest into a new directory. It refuses
existing destinations and rejects a changed source or an archived match.
The [manifest](gate-test-packet-v1.json) records the SHA-256, size, local
preflight and canonical comparisons against the six available archived
source GLBs. No match was found. The canonical check ignores exporter name
and JSON formatting only. It cannot establish live novelty.

The packet is ready for local inspection. WEB still requires a current
authenticated job list, guide, quote and verified balance before a manual
decision. APP requires independent approval, device eligibility and an
authorized time-limited cloud plan. No service upload, cloud launch or
credit expenditure is performed by the builder.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_gate_test_packet
mkdir -p outputs
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_gate_test_packet --output-dir outputs/new-gate-packet
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_gate_test_packet.py
```
