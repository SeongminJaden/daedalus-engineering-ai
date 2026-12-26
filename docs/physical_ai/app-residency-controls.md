# APP stress controls under a modeled residency budget

The [residency measurements](app-stress-residency-v1.json) provide packed geometry and full-mip RGBA8 estimates for four synthetic stress sources. The planner compares either one resident scene or two independent copies against an explicitly supplied MiB budget. It does not estimate application or driver overhead and cannot establish GPU eligibility.

The sequence starts at 128 cells and 512 pixels. Geometry-only and texture-only changes require the baseline to be declared complete. The combined change requires both single-axis controls. A declaration is a planning input, not an authenticated APP receipt. Only one candidate should be reviewed at a time. The planner never authorizes submission.

At an illustrative 128 MiB two-copy budget, the geometry-only case fits while the 4096-pixel cases exceed the model budget. At 256 MiB, both single-axis cases fit and the combined case remains gated on their completion. These are scenario limits, not a cloud allocation or measured VRAM.

```sh
.venv/bin/python -m scripts.plan_app_residency_controls --budget-mib 128 --copies 2
.venv/bin/python -m pytest -q tests/test_app_residency_controls.py
```
