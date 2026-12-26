# Hinged transfer gate workcell control

The [generator](../../scripts/prepare_workcell_gate_transfer.py) adds a deck,
pivot, rotating gate and translating pallet beside the pinned 002 workcell.
The original 147 geometry nodes and binary data are preserved. The new
station occupies a separate region beyond the original workcell bounds.

The [local control report](workcell-gate-transfer-v1.json) compares two
schedules at 201 times, spaced 5 ms apart. With synchronized opening, the
minimum horizontal separating-axis gap is 92.0 mm and no sample overlaps.
With delayed opening, 13 samples overlap and the worst axis gap is −9.893 mm
at 0.53 s. A negative gap indicates overlap of the two horizontal rectangles
at that sample. Their vertical ranges also overlap. The axis gap is not
a Euclidean surface distance.

The synchronized GLB has SHA-256
`82c481d6a66053731e2b3de0df088d6dba9e0a589acbfd1839d7a0378562b22d`.
The delayed schedule is a local positive control and is not a proposed
submission. These checks do not establish continuous clearance, contact
dynamics, collision with other objects, rendering or optimizer behavior.

The synchronized scene is a candidate for a future manual WEB or approved
APP review. Check the current job list, exact source identity, guide, quote
and available budget before any operation. The earlier 002 draft is a
different source and remains unquoted in the last authenticated observation.
No upload or service run was made for this candidate.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_workcell_gate_transfer
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.prepare_workcell_gate_transfer --variant synchronized --output LOCAL_NEW_FILE.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_gate_transfer.py
```
