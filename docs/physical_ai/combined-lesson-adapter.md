# Combined synthetic lesson adapter

The [adapter study](../../projects/manipulator/embodiment_combined_lesson_adapter.py)
fits a linear command fallback and convex support to 30 archived synthetic
training observations. The 12-point and 18-point sets share a teacher and
model lineage. Neither the bobbin nor flange outcomes enter the fit.

The fixed command-space evaluation contains 24 translations from a separate
origin, using eight signed directions at 40, 75 and 100 mm. All pass the
registered goal and displacement exclusions.

| Method | Commands issued | Issued radii |
| --- | ---: | --- |
| Frozen policy | 8/24 | 40 mm |
| Existing shell fallback | 16/24 | 40 and 75 mm |
| Combined lesson fallback | 16/24 | 40 and 75 mm |

All methods abstain at 100 mm. The combined fallback matches the shared
synthetic teacher to numerical precision on issued commands. It adds no
coverage over the shell control. The test measures command interpolation
against that teacher. It does not measure tracking, torque, stress or
hardware performance.

The [report](embodiment-combined-lesson-adapter-v1.json) preserves the
training and model hashes, fixed evaluation protocol, exclusions, commands
and abstentions. A future dynamic study needs an independently registered
fixture and paired design releases. The previously inspected flange target
cannot serve as an untouched test for this adaptation.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_combined_lesson_adapter`.

[Ejector-plate transfer](ejector-plate-transfer.md) tests two design releases. Both policies use the same base command, leaving fallback benefit unmeasured.
