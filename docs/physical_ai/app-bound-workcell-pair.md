# Closed-session review of paired desktop workcells

The [paired review](../../scripts/review_app_bound_workcell_pair.py) requires
two completed manual optimizer receipts, exact local source and settings
bytes, distinct declared cloud sessions and matching cloud receipt hashes.
Each cloud run must match its planned host, quote and storage and pass
declared closure and billing checks before the local geometry comparison runs.

```sh
.venv/bin/python -m scripts.review_app_bound_workcell_pair BUNDLE.json RECEIPTS.json CLOUD_FILES.json OUTPUT_FILES.json SETTINGS.json --build BUILD_ID --plan-as-of 2026-12-25T15:00:00+09:00
.venv/bin/python -m pytest -q tests/test_app_bound_workcell_pair.py
```

The two file maps contain private paths relative to their respective JSON
files. Each optimizer receipt adds `cloud_session_id`, `cloud_run_id` and
`cloud_receipt_sha256`. Keep all cloud and account evidence private.
The local synthetic controls do not establish an APP run, cloud approval,
billing authenticity or spending authority.

## Sampled fit screen

The [fit screen](../../scripts/screen_app_workcell_fit.py) consumes the bound
pair and checks each source independently against a supplied maximum margin
error. Changed fit decisions fail the screen. Missing sections remain
unresolved. This screen covers sampled mid-plane offsets only.

```sh
.venv/bin/python -m scripts.screen_app_workcell_fit PRIVATE_BOUND_REVIEW.json --max-delta-um 1
```

The local 001/002 input and closed-session binding regressions were checked again on 27 December. No completed APP receipts or approved cloud host were verified. The paired plan remains unstarted.

## Bound fit screening

The [fit wrapper](../../scripts/review_app_bound_workcell_fit.py) checks
both declared closed-session receipts before applying the sampled fit cap.
A missing or mismatched cloud receipt stops the fit screen. The wrapper
retains failed and unresolved cases and grants no spending authority.

```sh
.venv/bin/python -m scripts.review_app_bound_workcell_fit BUNDLE.json RECEIPTS.json CLOUD_FILES.json OUTPUT_FILES.json SETTINGS.json --build BUILD_ID --plan-as-of ISO_TIMESTAMP --max-delta-um 1
```

The example cap is illustrative. Use a task-specific limit fixed before
review. All receipt and output paths should remain private. The regression
uses synthetic evidence and establishes no APP execution.

The [cross-source control](web-high-detail-preflight.md#cross-source-identity-control) checks for byte-identical swaps between the paired sources before APP fit screening. A match requires manual review. It does not authenticate the output.

The [sampled camera screen](web-high-detail-preflight.md#sampled-camera-return-screening)
also accepts the declared-bound APP pair when camera rows are present.
Unbound sessions remain unresolved. The local synthetic controls do not
establish APP performance or approval.

The [camera witness localizer](web-high-detail-preflight.md#localizing-a-camera-witness)
can inspect a single site in an APP return after its session and output
identities have been checked. It does not authenticate the session.

The [grid sensitivity study](web-high-detail-preflight.md#camera-grid-sensitivity)
can check a localized APP witness after its receipt is bound. It is a local
sampling control and provides no APP execution evidence.
