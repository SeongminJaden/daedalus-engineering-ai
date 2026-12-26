# WEB workcell quality receipt

The [reviewer](../../scripts/review_web_workcell_quality_receipt.py) binds a
manually declared completed WEB motion receipt to the exact source and local
candidate hashes before running the motion, bushing and sampled camera gates.
It rejects APP receipts and mismatched outputs. A passing field match does
not authenticate a service run, credit debit or hardware performance.

The [synthetic control archive](web-workcell-quality-receipt-control-v1.json) retains the declared identity and fails the
motion and camera gates. No service output or live job was evaluated.
Keep the receipt private if it contains account information. The input
receipt follows the existing workcell motion receipt schema.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_web_workcell_quality_receipt
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_web_workcell_quality_receipt receipt.json candidate.glb
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_web_workcell_quality_receipt.py
```
