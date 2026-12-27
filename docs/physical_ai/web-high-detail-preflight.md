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

## Sampled camera return screening

The [camera screen](../../scripts/screen_workcell_camera_return.py) retains
site and view witnesses for visibility loss, added visibility and paired depth
error. WEB reviews must include camera samples. For APP, use a declared-bound
pair review with camera evidence enabled. Missing paired depth remains
unresolved. The depth cap must be fixed for the intended task before review.

In the [synthetic controls](workcell-camera-screen-v1.json), the identity
control is unresolved at six reverse-view sites with no paired visible rays.
A 5 µm bushing shift exceeds the illustrative 0.001 mm depth cap at two
views, with maxima of 0.044003 and 0.020983 mm. No visibility transitions
were observed at those witnesses. This is a static, sparse-ray measurement,
not a rendered image or a service result. A failed screen warrants inspection
of the source geometry and viewing angle before a report.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.screen_workcell_camera_return --control --max-depth-error-mm 0.001
```

For a private WEB review or declared-bound APP review, replace `--control`
with the review JSON path. The screen grants no spending authority.

## Localizing a camera witness

The [localizer](../../scripts/localize_workcell_camera_witness.py) records
the ray index, camera origin, unit direction and paired hit coordinates for
one registered site and view. It can also select the first visibility
transition. An absent witness is reported explicitly.

The [synthetic witness](workcell-camera-witness-v1.json) localizes the
shifted axial depth discrepancy at bushing-0-0, grid row 4, column 4.
The depth difference is 0.044003319 mm along the ray. Both hits are visible.
The identity reverse view has no visibility transition. This local evidence
does not measure a rendered image or establish a service defect.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.localize_workcell_camera_witness --control shifted --node bushing-0-0 --view axial
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.localize_workcell_camera_witness --control identity --node bushing-0-0 --view reverse --kind visibility
```

For an authorized return, supply `--source` and `--candidate` with the
registered source name and private candidate path. Verify the run receipt
separately before using the witness in a report.

A [camera issue draft](../../scripts/draft_workcell_camera_issue.py) requires
a matching reviewed output and a localized witness at the failed site. It
creates a local draft for manual review and never submits a report.

```sh
env -u PYTHONPATH .venv/bin/python -m scripts.draft_workcell_camera_issue PRIVATE_REVIEW.json PRIVATE_WITNESS.json --max-depth-error-mm 0.001
```

## Camera grid sensitivity

The [sampling study](../../scripts/audit_workcell_camera_sampling.py) repeats
one registered site and view with two shifted 7×7 grid phases and a centered
14×14 grid. The [synthetic controls](workcell-camera-sampling-v1.json) retain
the source and candidate identities, visibility transitions and worst rays.

For the axial 5 µm shift, the centered 7×7 grid found 12 paired depth errors
above 0.001 mm, with a maximum of 0.044003 mm. Both shifted phases found 14
each, with a maximum of 0.067169 mm. The centered 14×14 grid found 56, with
the same maximum to the displayed precision. Identity had zero exceedances
in all four grids. Counts depend on sample placement and density. These rays
do not represent independent images or a rendered pixel error.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.audit_workcell_camera_sampling --control shifted --max-depth-error-mm 0.001
```
