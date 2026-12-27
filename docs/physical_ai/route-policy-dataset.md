# Paired route design dataset

The [versioned dataset](embodiment-route-policy-dataset-v1.json) exports the registered label-roll to drain-collar decision as four design-policy inputs and eight mark outcomes. The short radial route has two observed simulated executions with a matching achieved-state handoff. The other six mark-level dynamic labels are null. Static failure, mass failure and blocked predecessors remain distinct.

The reader authenticates every row against seven pinned source files. It rejects changed labels, duplicate rows and split reassignment. All variants share one retrospective development group. The separate regression drain diagnostic starts after a radial predecessor and cannot be used as a continuous regression trajectory. There are no independent test groups or new simulations.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_route_policy_dataset
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_route_policy_dataset.py
```

Use `read_dataset(path, role="retrospective_development")` to verify an exported file. Keep all design variants in the same split.
