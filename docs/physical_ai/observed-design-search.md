# Design search over observed policy and execution evidence

The [search](../../projects/manipulator/embodiment_observed_design_search.py)
joins archived requests by design, commissioned release, policy, payload,
controller rates and Cartesian goal. Execution evidence must also match
the requested tick schedule. A supported command alone cannot qualify a
design. Complete gates, metrics and a trace are required.

For the registered socket, both 3.60 and 3.66 mm arms abstain. Their
recorded support margins are +44.349040 and +44.349064 mm. The diagnostic
ordering differs by approximately 24 nm and has no physical feasibility
significance. Neither design is selected.

The indicator control selects the lighter 3.60 mm arm using the respective
observed 64- and 48-tick schedules. At a common 64 ticks, the heavier arm
has a supported command but lacks a matching execution. No evidence is
borrowed across schedules.

The [decision archive](embodiment-observed-design-search-v1.json) retains
the inputs and missing evidence. This is a search over synthetic archived
results. It adds no simulation or hardware measurement.

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_observed_design_search
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_observed_design_search.py
```
