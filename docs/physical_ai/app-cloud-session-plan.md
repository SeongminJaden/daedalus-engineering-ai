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
