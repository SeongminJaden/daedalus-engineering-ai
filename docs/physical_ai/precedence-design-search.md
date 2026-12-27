# Design selection with task precedence

The [decision archive](embodiment-precedence-design-search-v1.json) joins observed design and policy results for two marks. It evaluates both orders using recorded achieved-state handoffs. Candidate designs share the same commissioning releases and policy identities across the comparison.

When the high mark must come first, no observed plan completes both marks. The adapted high-first suffix remains unassessed. If order is free and 4 s is allowed, the lattice-first plan uses combined entry and an isotropic second-leg adapter. At a 92 kPa cap the minimum-mass 3.59 mm wall reaches 91.782 kPa and 3.564153 N·m. At 91.5 kPa the 3.61 mm wall reaches 91.420 kPa and 3.568114 N·m. A 3.9 s deadline produces abstention.

This is retrospective selection from simulated routes. It does not establish a newly synthesized route, a physical arm change or hardware feasibility. Only permit order changes when the task contract allows them.

```sh
python -m projects.manipulator.embodiment_precedence_design_search
python -m pytest -q tests/test_embodiment_precedence_design_search.py
```
