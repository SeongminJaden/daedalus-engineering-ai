# APP input controls

The [offline plan](app-input-control-plan-v1.json) selects distinct source
questions from the pinned workcell and stress manifests. It starts with a
small conveyor import control and an independent low-load surface control.
Mechanical and perception cases follow the smoke control. The stress
experiment separates mesh detail from texture resolution before combining
both. No candidate is submitted automatically.

```sh
.venv/bin/python -m scripts.plan_app_input_controls --payload-limit-bytes 134217728
```

The 128 MiB threshold is an illustrative limit on the hypothetical packed
accessor and RGBA8 mip payload. It excludes runtime overhead and does not
establish GPU eligibility. Use repeated `--completed-sha256` arguments only
for independently verified APP completions. Proposed controls never unlock
their successors. A declaration does not replace a service receipt.

Before any authorized APP run, verify the local GLB's bytes against the
recorded hash, the current guide, host approval, cloud eligibility, quote
and balance. Compare source and result for the question listed in each row.
Retain actual output, runtime and credit evidence separately. The plan contains
no APP results and never authorizes spending.
