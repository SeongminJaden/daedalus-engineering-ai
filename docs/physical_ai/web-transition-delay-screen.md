# Directed clearance-transition delay screen

The [local screen](../../scripts/screen_workcell_transition_delay.py) applies
a caller-supplied maximum delay to the bounded crossing intervals in a
transition comparison. It preserves uncertainty and reverses the sign for
backward windows. A missing crossing remains unresolved. An earlier crossing
can have other consequences and requires separate review.

At a 5 ms cap, the four identical synthetic controls fall within the cap.
All four frozen controls remain unresolved because the candidate is already
below the threshold at the start. These controls use source surfaces and
supplied translations. They establish no new WEB job, physical contact or
service result.

```sh
.venv/bin/python -m scripts.screen_workcell_transition_delay COMPARISON.json --max-delay-s 0.005
.venv/bin/python -m pytest -q tests/test_screen_workcell_transition_delay.py
```

## Receipt-bound review

The [receipt adapter](../../scripts/review_workcell_delay_receipt.py) runs
the delay screen after binding the declared WEB receipt to the candidate.
For APP it also requires the declared closed cloud session review. A blocked
cloud review produces no delay screen. The checks do not authenticate the
service or authorize spending.

```sh
.venv/bin/python -m scripts.review_workcell_delay_receipt WEB_RECEIPT.json RETURN.glb --max-delay-s 0.005
.venv/bin/python -m scripts.review_workcell_delay_receipt APP_RECEIPT.json RETURN.glb --max-delay-s 0.005 --bundle BUNDLE.json --cloud CLOUD.json --plan-as-of 2026-12-26T12:00:00+09:00
```
