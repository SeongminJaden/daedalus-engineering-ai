# Does the tracking-budget winner clear its own link stock?

For each inspection-stair candidate, place all six hollow link blanks in their assembly frames at each saved configuration. OpenCascade computes distance and common material volume for each of 15 body pairs. A length qualifies for the paired tracking comparison only if all ten nonadjacent pairs have positive gaps throughout both sampled branches. The CAD helper marks common volume above 0.000001 mm³ as overlap and separated distance above 0.000001 mm as a positive gap; smaller contacts remain unresolved. Adjacent stock contacts are reported separately.

| Forearm | Overlap samples / 22, clone | Overlap samples / 22, teacher | Affected update indices, inclusive |
|---|---:|---:|---|
| Short | 19 | 19 | 9–27 |
| Nominal | 5 | 5 | 9–13 |
| Long | 11 | 11 | 9–19 |

Every nonadjacent overlap involved the base column and forearm. All three lengths met the 5 mm terminal tracking budget, yet none qualifies after the sampled stock screen. Nominal had the fewest affected configurations. Each branch/design also recorded 66 positive-volume overlaps and 44 touching or unresolved observations among adjacent body pairs.

The two branches and three arms supply 132 pose occurrences (89 unique design/configuration combinations). Repeated poses retain their source ticks and share CAD results. Existing joint states, teacher/clone actions, task timing and stock dimensions are unchanged. This single synthetic development task and its bare-link solids omit mounted hardware, tools, ground, fixtures and swept motion.

[Results and pair-level evidence](embodiment-demo-handoff-stock-choice-v1.json). Reproduce using the existing build123d/OpenCascade environment with `python -m projects.manipulator.embodiment_demo_handoff_stock_choice`.
