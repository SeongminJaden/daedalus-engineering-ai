# APP motion return review

A local review can bind a manually supplied APP motion receipt to the exact
bytes of a closed cloud-session receipt and its previously reviewed plan.
It checks the declared session, plan, quote, shutdown and resource inventory
before reviewing source-relative motion. The candidate must match the motion
receipt's source and output hashes. Optional geometry review uses the same
candidate.

```sh
.venv/bin/python -m scripts.review_app_motion_return BUNDLE.json MOTION.json CLOUD.json CANDIDATE.glb --plan-as-of 2026-12-26T12:00:00+09:00
.venv/bin/python -m pytest -q tests/test_review_app_motion_return.py
```

Supply the timestamp at which the plan was reviewed. Keep actual account,
billing and session records private. A declared binding does not authenticate
service output, verify a provider invoice or authorize spending. The regression
uses synthetic receipts and a frozen control. No APP run or cloud action is
performed by this tool.

The [paired motion review](paired-workcell-motion.md) additionally compares a declared WEB return with the APP return when source, build and settings match. It does not authenticate either service.
