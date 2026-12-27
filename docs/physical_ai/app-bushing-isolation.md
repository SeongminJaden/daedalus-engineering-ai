# APP workcell and static bushing input plan

The [local planner](../../scripts/plan_app_bushing_isolation.py) generates
two authored synthetic inputs from the same source. The full workcell has
392,202 triangle instances and 91,136 conservative texture pixels. The
static bushing has 3,376 triangle instances and 65,536 pixels. The smaller
input omits scene animation and context. It can help isolate an observed
static geometry or material issue, but cannot test scene-level behavior.

The [preflight record](app-bushing-isolation-plan-v1.json) contains input
hashes and dimensions. Both inputs fit the published count limits locally.
GPU memory, licensing, cloud eligibility and APP results remain unverified.
The planner requires a declared APP history to flag duplicate input hashes.
Check the live APP history and preset separately. WEB history cannot establish
APP novelty.

`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.plan_app_bushing_isolation`
rebuilds the plan. Optional `--history PRIVATE_APP_RECEIPTS.json` accepts
declared APP receipts. Optional `--output-dir NEW_DIRECTORY` writes the two
local input GLBs. Neither option authorizes spending or launches an application.
Any APP experiment requires host approval, an eligible cloud GPU, verified
billing and shutdown controls, and explicit user authorization.
