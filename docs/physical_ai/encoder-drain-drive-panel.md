# Paired drive selection across two tasks

The [evidence panel](embodiment-encoder-drain-drive-panel-v1.json) joins the verified encoder and drain-collar records at 100 g and 64 ticks. It checks plan hashes, matched geometry and policy, commissioning trace handoffs and distinct task traces. Three executions are observed across two drives and two tasks. The AK80 drain cell remains unobserved.

At the registered 3.70 N·m budget, AK70 passes both tasks with peaks of 3.698837 and 3.342279 N·m. AK80 fails the encoder at 3.706570 N·m. Tightening the common budget to 3.69 N·m leaves no observed eligible drive. For the drain task alone at 3.30 N·m, AK70 fails and AK80 remains unknown. Unknown results never qualify a design.

The selector minimizes forearm-plus-drive mass among fully observed eligible candidates. This is a retrospective decision over reused synthetic tasks. The AK70 tasks share one commissioning release and do not provide independent hardware or fresh holdout evidence. The panel performs no new simulation or training.

```sh
python -m projects.manipulator.embodiment_encoder_drain_drive_panel
python -m pytest -q tests/test_embodiment_encoder_drain_drive_panel.py
```
