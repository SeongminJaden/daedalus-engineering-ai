# High-detail workcell WEB preflight

The [local preflight](../../scripts/preflight_web_high_detail_workcell.py)
binds the authored workcell pair to archived input hashes and pinned
mid-bore measurements. It does not upload either file.

| Source | Bytes | Triangles | Mid-bore radial clearance |
| --- | ---: | ---: | --- |
| 001 | 1,220,000 | 167,370 | 16.953–16.966 µm |
| 002 | 3,344,668 | 499,146 | 19.784–19.790 µm |

Both sources have 147 nodes and 36 bushings. Source 001 matches completed
WEB job 400 and must not be resubmitted. Source 002 is a higher-detail
derivative of 001, with a different circumferential mesh. It has no exact
match in the 23 indexed historical jobs and no canonical match among the
six archived source GLBs checked. This does not establish live novelty.
Draft 731 was observed on 24 December. Its current state is unverified.

The [preflight record](web-high-detail-preflight-v1.json) retains the hashes
and source measurements. The clearance uses a centered rigid 19.96 mm pin
at the mid-plane. It supplies no optimizer output or full-depth clearance
certificate. Before any operation, verify the live job list, relevant
fixes, exact input and settings, quote, balance and outstanding commitments.
The expired session prevents those checks. No submission is authorized.

APP remains a separate cloud-only track. Its
[paired plan](app-workcell-pair-plan-v1.json) requires a verified baseline before
the high-detail case, along with host and spending authorization. No APP
execution or cloud resource is implied by this preflight.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.preflight_web_high_detail_workcell`.

## Local return review

The [receipt reviewer](../../scripts/review_web_high_detail_receipt.py)
requires a completed declared WEB receipt bound to the 002 input and
supplied output hashes. It checks sampled bore decisions, named surface
and connectivity fingerprints, and sparse camera rays. It validates
declared quote and debit consistency without authenticating the service.

The [synthetic controls](web-high-detail-receipt-controls-v1.json) show
zero fit changes for identity. A 5 µm shift of one bushing changes six
sampled fit decisions and one surface fingerprint. Camera visibility
counts remain unchanged across the 18 view-site rows. The shifted control
has a maximum paired visible depth error of 0.044003 mm. These are authored
faults, not WEB findings. Reproduce with
`.venv/bin/python -m scripts.review_web_high_detail_receipt --control shifted`.
For a real return, supply a private receipt JSON and the output GLB after
verifying the service record. Keep private evidence out of version control.

The reviewer retains changed fit samples and the worst sampled camera-depth
site. Use `--draft-bore` with a verified receipt and output to prepare one
local fit finding. The synthetic example is
`.venv/bin/python -m scripts.review_web_high_detail_receipt --control shifted --draft-bore`.
An identity control produces no draft. Review provenance and the selected
witness manually before any report.

## Cross-source identity control

The [source confusion control](../../scripts/study_workcell_source_confusion.py)
compares the authored 002 derivative against 001 as a deliberately incorrect
assignment. It changes 288 sampled fit decisions, compared with zero for
identity. At bushing-0-0 and an 18 µm offset, the margin changes from
−1.006754 to +1.812124 µm. These differences come from the authored mesh
variants and do not establish an optimizer defect.

The WEB receipt binder and APP fit wrapper reject an output whose exact
hash matches the other pinned source. This catches byte-identical swaps
only. A legitimate output can also equal another source, so review the
receipt manually. The [control record](workcell-source-confusion-v1.json)
retains the source identities and a witness.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_source_confusion
```

## Local review cost

The [local profile](web-high-detail-local-profile-v1.json) runs one isolated
CPU worker per synthetic control on an Apple arm64 machine. Identity took
10.130 s wall and 8.457 s CPU with 365,166,592 bytes peak RSS. The shifted
control took 10.045 s wall and 8.274 s CPU with 381,648,896 bytes peak RSS.
The controls changed zero and six fit decisions respectively. Timings include
reviewer imports and source loading. One run per control is not a benchmark
distribution. These are local measurements, with no service, GPU or credit cost.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.profile_web_high_detail_review
```
