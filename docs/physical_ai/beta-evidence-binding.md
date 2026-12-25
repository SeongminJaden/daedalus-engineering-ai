# Binding local measurements to a beta receipt

The [binding check](../../scripts/bind_beta_evidence_receipt.py) compares a
locally generated WEB motion or APP return packet with a manually transcribed
receipt. It requires an independently pinned input SHA-256 and checks the
returned file hash against the packet. The check also flags missing build,
preset or receipt reference, incomplete status and a posted debit above the
quote. It cannot authenticate the receipt or authorize spending.

Use a private JSON file outside version control with schema
`daedalus.beta_run_receipt.v1` and fields `track` (web or app), `run_id`,
`input_sha256`, `output_sha256`, `status`, `build`, `preset`,
`receipt_reference`, `elapsed_seconds`, `quoted_credits` and
`posted_debit`. Numeric amounts must be known and nonnegative. A pending
charge must be reconciled separately with the account ledger. Do not publish
account identifiers, receipts or the private budget.

```sh
.venv/bin/python -m scripts.bind_beta_evidence_receipt PACKET.json PRIVATE_RECEIPT.json --track web --input-sha256 INPUT_SHA256
.venv/bin/python -m pytest -q tests/test_bind_beta_evidence_receipt.py
```

A fields-match result only checks consistency of supplied fields. Verify the
source receipt and current account state independently. No live receipt is
included in this example.

Optional packet measurements with unresolved or incomplete status prevent a
field match. A matching receipt still does not authenticate the receipt or
establish a successful product test.

For APP return and WEB occlusion packets, the binding also checks the source
and return hashes inside the primary measurement and resolved optional
measurements. WEB motion packets bind the animated input, pinned base geometry
and optional lift-visibility measurement to the same receipt. This prevents a
measurement from a different pair of assets being attached to an otherwise
matching receipt.
