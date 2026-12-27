# Paired morphology and IK endpoint dataset

The [exporter](../../projects/manipulator/embodiment_frame_ik_dataset.py) builds a source-bound dataset from the [reciprocal IK](frame-cross-length-ik.md) and [paired route](frame-route-length-paths.md) reports. The [versioned export](embodiment-frame-ik-dataset-v1.json) contains 18 records across three marks, two transfer directions and three IK budgets. Each record retains the design identities, donor joint seed, command, static checks and failed gates.

All records belong to one reused development route. The split prohibits training use and makes no held-out claim. Three static endpoints pass. The other 15 retain their failure gates. Three deduplicated short-arm execution references identify the original commands. All counterfactual endpoint dynamic outcomes and trace IDs remain null. The original short-arm executions do not establish dynamics for copied or retargeted endpoints.

Validation regenerates the expected dataset from pinned source evidence and rejects changes even if the content hash is recomputed. Tests cover altered split labels, fabricated dynamic outcomes, changed seeds and duplicates.

```sh
python -m projects.manipulator.embodiment_frame_ik_dataset > /tmp/frame-ik-dataset.json
python -m projects.manipulator.embodiment_frame_ik_dataset --validate /tmp/frame-ik-dataset.json
python -m pytest -q tests/test_embodiment_frame_ik_dataset.py
```
