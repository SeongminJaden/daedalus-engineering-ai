# Proposed WEB workcell motion follow-up

The [offline card](web-workcell-motion-followup-v1.json) identifies one
synthetic animated workcell for a possible WEB comparison. The source hash
differs from the historical job 400 input. The card does not establish that
the current job list lacks a duplicate or that the service has a fix.

The question is whether both staggered pin translations survive optimization.
If authenticated access returns, check the current job list and relevant
receipts first. Verify the exact file hash, current guide, quote, balance and
outstanding jobs before any confirmation. Stop if any check is unavailable.
Do not repeat completed jobs 400 or 402.

The [motion return audit](../../scripts/audit_complex_workcell_motion_return.py)
checks named root translations. The [capture screen](complex-workcell-capture-screen.md)
provides source-only camera timing context. Record actual output size, runtime,
credit debit and manual findings separately from automatic logs. No upload
or job is authorized by this card.

```sh
.venv/bin/python -m scripts.plan_web_workcell_motion
.venv/bin/python -m pytest -q tests/test_plan_web_workcell_motion.py
```

The offline card checks primary input receipts for jobs 346, 350, 356, 386,
388, 390, 392, 398, 400, 402 and 405. Matching any of these hashes is rejected. This historical subset cannot
establish novelty against the live job list. Check the authenticated list
before any future submission.

## Single-file preparation

The [packet builder](../../scripts/prepare_web_motion_single_case.py) writes
one animated GLB and its source-bound manifest to a new directory. It checks
the historical exact hashes and available archived scene fingerprints, and
records the two translation tracks at five source times. Its checks cannot
establish novelty against the live job list or confirm animation support.

```sh
.venv/bin/python -m scripts.prepare_web_motion_single_case --output-dir NEW_DIRECTORY
.venv/bin/python -m scripts.prepare_web_motion_single_case --verify-dir NEW_DIRECTORY
```

The manifest leaves the quote and live verification unresolved. No service
submission is authorized by preparing the packet.
