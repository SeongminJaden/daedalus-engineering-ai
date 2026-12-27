# Policy ties in embodiment selection

The [archived comparison](embodiment-ejector-policy-tie-transfer-v1.json) selects minimum mass using the ejector fixture alone. The 3.59 mm design passes with both frozen and combined policies. Their development commands share one executed trace, so this evidence does not distinguish the policies. The fixed tie rule prefers the frozen policy.

On the held-out lattice family, the frozen choice passes 1 of 3 registered conditions and the combined choice passes 2 of 3. At height 95 the frozen policy abstains. Both withhold motion at height 45, leaving physical feasibility unknown. The 3.61 mm comparator has the same coverage.

The comparison reuses commissioning releases and archived simulations. Four unique target traces support the 12 design-policy-condition rows. This is a retrospective family split, not a new simulation, policy training run or hardware trial. Include withheld conditions in the denominator.

```sh
python -m projects.manipulator.embodiment_ejector_policy_tie_transfer
python -m pytest -q tests/test_embodiment_ejector_policy_tie_transfer.py
```
