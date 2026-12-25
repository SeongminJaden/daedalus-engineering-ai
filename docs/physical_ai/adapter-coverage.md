# Cascade coverage after training-only rotation augmentation

The [coverage evaluator](../../projects/manipulator/embodiment_adapter_coverage.py)
loads the hash-pinned tooling-stop adapter and its frozen predecessors. It
compares the full command cascade at one declared origin over a Cartesian
7 × 7 × 7 displacement grid, excluding zero. The grid is a support diagnostic
and may include training points. No fitting or policy changes occur here.

Of 342 requests, 154 preserve the original command, eight gain a fallback
command and 180 remain abstentions. The result measures support at this origin
and grid resolution. It does not establish independent task success, dynamic
feasibility or generalization. The separate tooling-stop trial used an
already-supported command and therefore showed no incremental task benefit.

Generate with
`OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_adapter_coverage`.
Verify with
`OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_adapter_coverage.py`.
The [coverage archive](embodiment-adapter-coverage-v1.json) retains every grid
request and branch outcome.
