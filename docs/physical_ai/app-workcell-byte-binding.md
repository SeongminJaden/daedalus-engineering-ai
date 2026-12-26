# Desktop workcell input binding

The [local binding check](../../scripts/bind_app_workcell_plan.py) verifies
the bytes of both pinned synthetic workcells before proposing the next
desktop case. It binds declared run receipts to the exact settings file and
desktop build. A changed source, duplicate run, mismatched settings or
out-of-order high-detail receipt is rejected.

Prepare a private JSON list of manual receipts and a nonempty JSON settings
file. The settings digest is over the original bytes, including whitespace.
Use the same build and settings for the paired cases.

```sh
.venv/bin/python -m scripts.bind_app_workcell_plan receipts.json settings.json --build BUILD_ID
.venv/bin/python -m pytest -q tests/test_bind_app_workcell_plan.py
```

The output establishes local byte identity and checks declarations only.
It does not verify an actual desktop run, host approval, cloud cost, license
or spending authority. No APP job was run for this check. Review the host,
session and credit evidence separately before any authorized run.
