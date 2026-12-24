# Paired shelf episode evidence, version 1

The export joins three pinned reports: the frozen-policy design decision, the paired command comparison and the later nominal authored diagnostic. Each episode identifies its design hash, command source, policy hash when applicable, initialization protocols, evaluation group and whole-task split. The group binds the registered shelf task, source record and common joint seed. The file also records the matched nominal posture, frozen-model lineage, controller, payload, limits, goals and deadlines. This is reused synthetic evaluation evidence, with no recorded hardware measurements or training authorization.

Six distinct episodes cover all eight design × command × initialization views. The short arm defines both initialization protocols; its frozen and authored episodes each serve both views. Each of the eight executed legs appears once in the execution table, keyed by its source trace hash. Episode steps link to the table and to source records. Metrics refer to achieved tracking and modeled physical demands. No joint trace is copied.

| Checkpoint evidence | Count |
|---|---:|
| Observed short-arm executions | 6 |
| Nominal matched-start diagnostics | 2 |
| Nominal common-start clone abstention | 1 |
| Successors blocked by a predecessor | 6 |
| Nominal common-start authored checkpoints without matching evidence | 3 |

Both nominal diagnostics began with the same verified base-column/forearm overlap; neither qualifies as a successful physical execution. The source design decision selects the short arm under the frozen-policy screen. The later authored diagnostic adds a matched observation; it does not change that decision. The validator checks the content digest and compares the complete document to an export regenerated from pinned reports, including statuses, execution IDs, source pointers and split. This audit runs entirely from local evidence files.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_episode_export > /tmp/shelf-evidence.json
cmp /tmp/shelf-evidence.json docs/physical_ai/embodiment-shelf-episode-evidence-v1.json
.venv/bin/python -m projects.manipulator.embodiment_shelf_episode_export --verify docs/physical_ai/embodiment-shelf-episode-evidence-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_episode_export.py
```
