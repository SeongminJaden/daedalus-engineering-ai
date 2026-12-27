# Azure APP budget estimate

The [public retail snapshot](azure-app-retail-prices-v1.json) was checked on
28 December 2026 for Korea Central Linux on-demand consumption meters.
Microsoft lists the [RTX PRO 6000 BSE sizes](https://learn.microsoft.com/en-us/azure/virtual-machines/sizes/gpu-accelerated/nc-rtxpro6000-bse-v6-series)
as 24 GB for NC36ds and 96 GB for NC144ds. Both exceed the guide's 16 GB
minimum on paper. Fractional GPU acceptance, driver support, quota and
account-specific availability remain unverified.

| Proposed session | Hours | Public rate | Compute estimate |
| --- | ---: | ---: | ---: |
| NC36ds, initial check | 2 | USD 1.947/h | USD 3.894 |
| NC144ds, four sessions | 8 | USD 8.613/h | USD 68.904 |

Compute totals USD 72.798. Adding a provisional USD 10 for other costs and
20% reserve gives USD 99.3576 before tax. This leaves USD 0.6424 below the
proposed USD 100 budget. The USD 10 allowance is unverified and may be
insufficient for disks, networking, licenses or retained resources. The
estimate is not an account quote or permission to provision. Verify the
complete quote, credit coverage and shutdown controls before requesting
authorization.

The [Azure Retail Prices API](https://prices.azure.com/api/retail/prices)
is public. The estimator excludes Windows, Spot, reservation and DevTest
meters. It rejects missing or ambiguous on-demand rates.

```sh
.venv/bin/python -m scripts.quote_aeropyle_azure_trial
.venv/bin/python -m scripts.quote_aeropyle_azure_trial --refresh
.venv/bin/python -m pytest -q tests/test_quote_aeropyle_azure_trial.py
```

Microsoft states that [startup credits](https://learn.microsoft.com/en-us/startups/benefits/use-azure-credits)
cover eligible Azure consumption and exclude third-party Marketplace
purchases. [Google Start](https://cloud.google.com/startup/benefits) requires
plans to seek venture funding and a company founded within 24 months.
[Google's free trial](https://docs.cloud.google.com/free/docs/free-cloud-features)
has separate eligibility, and [GPU quota](https://docs.cloud.google.com/deep-learning-vm/docs/troubleshooting)
is not granted by default to trial accounts. [Nebius startup credits](https://nebius.com/startups)
require approved venture backing. No offer, quota or billing coverage was
confirmed for this account. No application or cloud action was performed.
