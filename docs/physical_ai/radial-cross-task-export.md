# Paired cross-task design inputs and outcomes

The v1 exporter produces two JSON tables linked by a stable pair ID. Each input identifies a complete design, frozen policy, task, protocol and evaluation split. Each outcome retains the source policy decision, task and sampled-gate results, optional observations and supporting archive digests. The coverage digest and zero-based source-row index locate the original record. Task-family grouping keeps both placements and both vertical protocols on the same evaluation side. The training section identifies the upstream dogleg and terrace data by digest; the export is evaluation-only.

The seven input/outcome pairs represent five task identities across three reused held-out families. Three direct-entry abstentions retain null task and gate outcomes. The unsuccessful vertical sequence retains two passed legs, one stress failure and three blocked legs; its completion time remains null. Missing fields in the coverage report remain absent. These rows provide synthetic evidence for one design and one model. They do not supply training examples, measured hardware outcomes or an execution for the excluded 4 mm wall.

From the repository root, export and verify a local copy:

```sh
.venv/bin/python -m projects.manipulator.embodiment_radial_cross_task_export > radial-pairs.json
.venv/bin/python -m projects.manipulator.embodiment_radial_cross_task_export --validate radial-pairs.json > verified-pairs.json
cmp radial-pairs.json verified-pairs.json
```

Validation regenerates the hash-pinned coverage audit offline and checks both ordered tables, pair identities, fields, values and source digests. The canonical output is 9,350 bytes including its trailing newline, with SHA-256 `3fcc842f2fe9431778e0550f6ee569f310d9a3fd769b6c263c5d5b9777dbffa4`.
