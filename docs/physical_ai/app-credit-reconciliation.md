# APP credit receipt reconciliation

The [local reconciler](../../scripts/reconcile_app_credit_receipt.py) checks
a supplied receipt against posted balances, a quote and the APP allocation.
It never changes the private budget ledger or authorizes a run. Keep real
receipts, balances and command output private.

A receipt declares the run ID, the posted balance basis, whether all account
movements are included, and whether the APP track was verified. Each
transaction has a unique ID, status, track and credit amount. APP transactions
also carry the matching run ID. The posted balance must change by the sum of
settled debits. Pending APP debits are counted once against the allocation,
along with prior APP spending and other outstanding APP commitments. Those
prior values must exclude the current run. A missing transaction is not
evidence of a free run. A verified zero-cost result requires an explicit
`zero_cost_verified` declaration.

Unknown balance semantics, unverified track identity, missing movements,
quote overruns or insufficient allocation require review. Refunds, resets and
credits from other sources require separate reconciliation. Inputs are
declarations that must be checked against the service. The synthetic fixtures
in the tests demonstrate the schema without exposing account data.

```sh
.venv/bin/python -m scripts.reconcile_app_credit_receipt PRIVATE_RECEIPT.json
```
