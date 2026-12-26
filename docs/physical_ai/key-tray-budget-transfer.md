# Key-tray stress-cap sensitivity

The [budget transfer](embodiment-key-tray-budget-transfer-v1.json) reconstructs
a mass-first selection rule from manifold and reed-switch evidence, then
scores the frozen rule on the paired key-tray data. The registered 95 kPa
decision selects 4.1 mm and passes the primary mark.

The retrospective cap sweep finds a 225 Pa interval where the rule abstains
despite an observed feasible key-tray prefix. Another interval selects
4.1 mm while the 8.153 g lighter 4.0 mm prefix is also feasible.
These intervals were identified after inspecting the transfer results.
The full-route rule abstains across the declared 90–97 kPa domain because
the development reed-switch suffix was excluded. The key-tray 4.0 mm
second mark remains unmeasured.

No new simulation or physical measurement was performed. The report SHA-256
is `e877700079021fe02d23205d94061c6c8adc0feab17296b381ccc0876f658391`.

```sh
.venv/bin/python -m projects.manipulator.embodiment_key_tray_budget_transfer
.venv/bin/python -m pytest -q tests/test_embodiment_key_tray_budget_transfer.py
```
