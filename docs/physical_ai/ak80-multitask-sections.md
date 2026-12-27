# AK80 selection across mandatory tasks

The [decision record](embodiment-ak80-multitask-sections-v1.json) joins the
registered encoder outcomes to the [drain comparison](ak80-drain-section-pair.md)
by design, policy, limits and achieved release. Encoder-only selection is
sealed before the drain record is opened. Each task starts from the
corresponding commissioned release.

| Section | Encoder | Drain | Both required |
| --- | --- | --- | --- |
| 3.0 mm | Withheld, 95.977 kPa static stress exceeds 92 kPa | Passed | Ineligible |
| 3.5 mm | Failed, 3.706570 N·m exceeds 3.700 N·m | Passed | Ineligible |

Drain-only selection chooses 3.0 mm at 1.142203 kg. The mandatory two-task
decision abstains. The encoder trajectory for 3.0 mm is null because it was
withheld before simulation. No transfer result is attributed to a nonexistent
encoder-only choice.

This is a retrospective join of synthetic results. The tasks reset to each
arm's own release, so the record does not evaluate a sequential route or
independent hardware performance. No new simulation was run.

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak80_multitask_sections > /tmp/multitask.json
cmp /tmp/multitask.json docs/physical_ai/embodiment-ak80-multitask-sections-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_ak80_multitask_sections.py
```

Report SHA-256 `668173f6e3cea9bec95e99d919a723b45e119400ff58e7d04d122bc313ff099e`.
