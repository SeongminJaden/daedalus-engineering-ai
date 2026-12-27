# Policy-conditioned selection across two datums

The [selector](../../projects/manipulator/embodiment_two_datum_design_search.py)
consumes pinned ejector and lattice execution records for two commissioned
wall designs. It checks release and trace identities, retains missing or
abstained tasks as unassessed, and minimizes assembly mass over designs
that pass every required task and inclusive constraint. It performs no new
simulation or policy training.

| Stress cap | Torque cap | Selected wall |
| --- | --- | --- |
| 92.0 kPa | 3.70 N·m | 3.59 mm |
| 90.8 kPa | 3.70 N·m | 3.61 mm |
| 92.0 kPa | 3.562 N·m | 3.59 mm |
| 90.8 kPa | 3.562 N·m | No eligible design |

All scenarios retain the 1.20 kg mass cap, 1 mm tracking limit and 2 s
duration cap. Under the joint reserves, the 3.59 mm lattice run exceeds
the stress cap by 190.516 Pa and the 3.61 mm run exceeds the torque cap
by 0.002596 N·m. Both policies issue shared commands, so four unique
simulations support eight task/design/policy records. Both policies
therefore produce the same selection. The fallback's benefit remains
unmeasured.

The [selection record](embodiment-two-datum-design-search-v1.json) contains
the constraints, margins, trace identities and unassessed states. The
tighter caps are illustrative sensitivity scenarios applied to reused
evidence. They do not establish prospective generalization or hardware
performance.

Reproduce with
`env -u PYTHONPATH .venv/bin/python -m projects.manipulator.embodiment_two_datum_design_search`.
