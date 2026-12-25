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
establish GPU eligibility. A `--completed-sha256` declaration prevents a
duplicate proposal but cannot unlock a successor. Supply
`--verified-completion PRIVATE_RECORD.json` for each manually verified
completion. The record binds the source, local measurement, returned file and
APP receipt, and requires explicit verification of the control pass and final
billing. A failed control can be marked with `--completed-sha256` to avoid a
duplicate without unlocking its successors. The tool cannot authenticate the
receipt. Proposed controls never unlock successors.

Before any authorized APP run, verify the local GLB's bytes against the
recorded hash, the current guide, host approval, cloud eligibility, quote
and balance. Compare source and result for the question listed in each row.
Retain actual output, runtime and credit evidence separately. The plan contains
no APP results and never authorizes spending.


The APP evidence packet supports `smoke`, `roller`, `stress-base`,
`stress-mesh`, `stress-texture` and `stress-combined` using their exact
pinned source files. Stress controls compare sampled heights and texture
area means where available. A passing integrity binding does not establish
that the product passed the test.

```sh
.venv/bin/python -m scripts.build_app_return_evidence smoke RETURNED.glb --tolerance 0.1
.venv/bin/python -m scripts.plan_app_input_controls --payload-limit-bytes 134217728 --verified-completion PRIVATE_RECORD.json
```

The planner binds each verified completion to the pinned source for its named
case and requires the corresponding measurement schema and a passing local
screen. The packet names `louver`, `bin` and `cable` map to the planner's
`thin-wall`, `access` and `routing` cases. A receipt for another source or an
incomplete screen cannot unlock a successor. These checks do not authenticate
the receipt or authorize a run.

The same case-bound check is used by the single-case preparation and preflight
commands when they read verified completion records.
