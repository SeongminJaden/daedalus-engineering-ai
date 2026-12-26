# Section choice under explicit task coverage

The [decision study](../../projects/manipulator/embodiment_coverage_section_choice.py)
requires every requested mark to have an issued command, a native demand-gate
allowance and a successful simulated trace. Missing evidence and policy
abstentions block selection. Among qualifying sections it chooses minimum
mass. The comparison uses independent 32-tick starts and a 125 g payload.

| Required marks | Selected section |
| --- | --- |
| Both guide-rail marks | 40 × 80 × 3.56 mm |
| First guide-rail and first clip-tower marks | 50 × 70 × 3.5 mm |
| Both marks of both non-bore families | None |
| All six marks including offset bore | None |

The lighter arm weighs 1.160662 kg versus 1.165652 kg. Its newly simulated
first clip-tower mark passes at 0.409 mm error, 3.459 N·m peak requested torque,
90.736 kPa stress and zero clipped ticks. Both arms abstain on the second
clip-tower mark and both bore marks. The lighter arm also fails the second
guide-rail mark. Unexecuted outcomes remain unknown.

The [report](embodiment-coverage-section-choice-v1.json) retains all twelve
design-by-mark slots, source hashes, the new trace and selection blockers.
This is retrospective selection from simulated evidence, without hardware
qualification or new policy training.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_coverage_section_choice
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_coverage_section_choice.py
```
