# Local WEB bushing issue drafts

The [draft tool](../../scripts/draft_web_bushing_issue.py) binds a manually
declared WEB receipt to the authored source and returned GLB hashes. It runs
the [combined local screen](workcell-bushing-acceptance.md) and prepares one
supported finding with numerical witnesses. Clearance and material findings
are separated. An unsupported or unresolved result does not produce a draft.

A receipt uses schema `daedalus.workcell_bushing_receipt.v1` with `track`
set to `WEB`, `status` set to `completed`, and `source_sha256`,
`output_sha256`, `settings_sha256`, `run_id` and `build` fields.
The receipt is a declaration. Check the actual workspace receipt, settings
and redacted screenshot before any manual report. The tool cannot authenticate
service provenance or determine the root cause.

`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.draft_web_bushing_issue --control bore`
and `--control material` exercise separate synthetic faults. For a local
return, pass the receipt JSON and GLB paths instead. The tool does not submit
reports, upload files or spend credits. No service defect has been established
by the synthetic controls.

## Concurrent findings

A synthetic combined control can contain both a bore contraction and a localized
texture fault. Use `--control both --mechanism bore_clearance` or
`--control both --mechanism material` to prepare one finding at a time.
For a declared return, `--mechanism` selects an observed witness; a missing
mechanism yields no draft. Multiple local findings do not prove independent
service causes. Verify each against the actual receipt before reporting.

[Compact bushing isolation](web-bushing-isolation.md) preserves a single static leaf for local clearance and material review. The dual-fault control is synthetic.

[Derived witness verification](web-bushing-isolation.md#verify-the-derived-witness)
checks local clearance and material findings independently before proposing a
smaller reproducer. Service reproduction on the extracted input is unverified.
