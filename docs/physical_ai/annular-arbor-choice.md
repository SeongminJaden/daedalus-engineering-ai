# Selecting one robot design for indexing and arbor positioning

The [two-task selector](../../projects/manipulator/embodiment_annular_arbor_choice.py)
joins the [indexing evidence](annular-reference-choice.md) and
[label-arbor transfer](ak70-label-arbor-lengths.md) by exact arm identity and
commissioning release. It checks matching payload, clocks and original
limits. The tasks retain separate policy hashes and starting states.
The [decision receipt](embodiment-annular-arbor-choice-v1.json) records
per-task margins and the joint outcome for each design/reference option.

At the original limits, minimum feasible mass and then fewest indexing
segments select the 125.462 mm arm with one endpoint reference. A 0.50 mm
sampled indexing arc cap selects four segments on the same arm. Adding a
0.35 mm arbor endpoint cap selects the 145.462 mm arm with four segments.
Its arbor error is 0.339 mm versus 0.363 mm for the shorter arm. A further
3.50 N·m torque cap leaves no qualifying option. Missing evidence cannot
qualify a design.

This is a retrospective comparison of separately initialized simulated
movements at 110 g. The indexing reference begins at an achieved station
hold, and the arbor movement begins at the commissioned release. No movement
between tasks, continuous clearance, unseen-task generalization or hardware
performance was assessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_arbor_choice > /tmp/annular-arbor-choice.json
cmp /tmp/annular-arbor-choice.json docs/physical_ai/embodiment-annular-arbor-choice-v1.json
```
