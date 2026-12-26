# Grouped evaluation splits across archived tasks

The [split auditor](../../projects/manipulator/embodiment_grouped_lineage_split.py)
combines three pinned episode exports while preserving their source roles,
failed or censored marks and commissioning identities. Connected components
keep task families and shared execution traces on the same side of a split.

The 12 archived episodes yield four fixture and task-trace-disjoint
leave-group-out folds. Each fold still shares two drive release hashes
between development and evaluation. Requiring independent commissioning
joins all 12 episodes into one component, so no nonempty strict fold exists.

The [archive](embodiment-grouped-lineage-split-v1.json) is for retrospective
evaluation only. It grants no training permission. Independent commissioning
and fresh held-out fixtures are needed before claiming release-independent
generalization.

```sh
env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_grouped_lineage_split
env -u PYTHONPATH .venv/bin/python -m pytest -q tests/test_embodiment_grouped_lineage_split.py
```
