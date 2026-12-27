# APP cloud session planning screen

The [example](app-cloud-session-example-v1.json) contains invented prices and unverified evidence flags. It is a planning fixture. It does not describe an actual provider quote or an approved session.

Run the screen with an explicit timezone-aware review time.

```sh
.venv/bin/python -m scripts.check_app_cloud_session_plan docs/physical_ai/app-cloud-session-example-v1.json --as-of 2026-12-25T15:00:00+09:00
```

The screen requires declarations for host approval, license eligibility, GPU and driver, CPU and RAM, quota and capacity, verified shutdown, residual costs and a current quote. These declarations require independent verification. The example remains blocked.

The estimate includes the full proposed VM duration, active storage, residual storage duration, other costs, tax and contingency. The default 120-minute limit is a planning assumption. Enter all charges in USD and include licenses, network and other fixed costs in the quoted components without double counting. An unknown cost blocks the screen. The screen never launches resources or authorizes spending, even when ready for manual review. Actual provisioning requires separate user authorization and verified time-limited shutdown.

## Multiple sessions

The [synthetic schedule](app-cloud-schedule-example-v1.json) demonstrates one
lower-cost session and four higher-cost sessions. Its illustrative total is
USD 99.01 after per-session rounding, assumed tax and contingency. It remains
blocked because no live evidence has been verified.

```sh
.venv/bin/python -m scripts.check_app_cloud_schedule docs/physical_ai/app-cloud-schedule-example-v1.json --as-of 2026-12-25T15:00:00+09:00
```

The schedule screen checks overlapping VM intervals, quote coverage and the
aggregate budget. Storage IDs must be distinct, with each session accounting
for its own active and residual storage. Shared storage requires a separate
resource-level estimate. No credit is deducted from the estimate. All inputs
are declarations, and the result never authorizes spending.

## Public Azure price check, 25 December 2026

The [Azure Retail Prices API](https://prices.azure.com/api/retail/prices) returned USD 1.947/hour for `Standard_NC36ds_xl_RTXPRO6000BSE_v6` and USD 8.613/hour for `Standard_NC144ds_xl_RTXPRO6000BSE_v6` in Korea Central. Both were Linux non-Spot Consumption meters effective 1 October 2026. The meter IDs were `c41b54e7-0565-5edb-84fe-b0d5e786e16f` and `03c8c7cc-2aed-57bb-bf59-80c3b20226ed` respectively. These public list rates are not an account quote or proof of capacity. The [size documentation](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nc-rtxpro6000-bse-v6-series) lists 132 and 516 GiB RAM and a family range of one-quarter to two RTX PRO 6000 96 GB GPUs. Verify exposed VRAM, graphics licensing, host approval, quotas and residual charges before any authorized launch. No resources were provisioned.

The [dated public rate snapshot](azure-nc-list-rates-20261225.json) can be
used for a compute-only sensitivity estimate. The default two-hour fractional
and four two-hour full sessions total USD 72.798 in public list compute
charges. Storage, residual disks, network, licensing, tax and other charges
remain unknown. This is not a current account quote or authorization.

```sh
.venv/bin/python -m scripts.estimate_app_azure_list_cost --fractional-minutes 120 --full-minutes 120 120 120 120
```

## Post-session receipt review

The [receipt review](../../scripts/check_app_session_receipt.py) checks a
manually supplied cloud session against its declared shutdown deadline,
resource cleanup and uniquely identified USD charges. Pending charges, active
residual resources, missing verification and quote overruns require review.
Zero-cost sessions require explicit zero-cost evidence. Charges must match
the run and host. This tool never stops resources or authenticates receipts.

```sh
.venv/bin/python -m scripts.check_app_session_receipt PRIVATE_RECEIPT.json
.venv/bin/python -m pytest -q tests/test_check_app_session_receipt.py
```

## Quote ceilings before manual review

The single-host and multi-session bundle screens require a declared
`quote_max_usd` for each session. It must cover the estimated full cost,
including contingency, and fit the session budget. The sum of quoted ceilings
must also fit the schedule budget. For example, two USD 8 ceilings exceed a
USD 15 schedule budget even when the estimated total is USD 14.26.
A missing quote blocks review. These checks never verify a live quote or
authorize spending.
