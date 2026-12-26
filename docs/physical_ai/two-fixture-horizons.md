# Two-fixture design choice

The [paired decision](embodiment-two-fixture-horizons-v1.json) binds the
manifold selection evidence and the previously observed reed-switch transfer
to each wall's own commissioning release. The same frozen policy, load and
registered constraints apply. This is a retrospective comparison of two
synthetic task families, with different roles in policy selection.

For the first mark on both fixtures, the registered 95 kPa cap selects
4.1 mm. The 4.0 mm manifold prefix exceeds the cap. At an illustrative
97 kPa cap both walls are eligible and mass-first selects 4.0 mm.
Neither cap supports a full-route choice. The reed-switch second requests
were excluded before inference, and the missing outcomes remain unknown.

No new simulation or hardware measurement was performed. A prospective
fixture with independently specified, supported requests would be needed
to assess the missing route horizon.

```sh
.venv/bin/python -m projects.manipulator.embodiment_two_fixture_horizons
.venv/bin/python -m pytest -q tests/test_embodiment_two_fixture_horizons.py
```
