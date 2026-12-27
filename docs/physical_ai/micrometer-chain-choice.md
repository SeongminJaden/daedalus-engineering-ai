# Design choice for a continuous micrometer inspection route

The [decision archive](embodiment-micrometer-chain-choice-v1.json) reuses
hash-pinned simulated traces for the lattice, high datum and inclined strip.
The shared lattice entry is followed by the combined or isotropic policy.
The combined policy abstains at the high datum. Its full route therefore has
no strip outcome. The conditional strip comparison starts at the achieved
isotropic high state for both methods and cannot establish a continuous
combined-policy route.

The selector minimizes released mass across the two designs, subject to the
registered tracking, stress, torque and clearance gates. Each mark takes
2 seconds in the simulation. A full route takes 6 seconds. The table uses
illustrative caps, applied per mark.

| Stress and torque caps | Conditional strip, both policies | Full isotropic route | Full combined route |
| --- | --- | --- | --- |
| 92 kPa, 3.70 N·m | 3.59 mm | 3.59 mm | No selection |
| 90 kPa, 3.70 N·m | 3.61 mm | No selection | No selection |
| 91.5 kPa, 3.70 N·m | 3.59 mm | 3.61 mm | No selection |
| 91.5 kPa, 3.58 N·m | 3.59 mm | No selection | No selection |

The 3.59 mm design weighs 1.168143 kg and the 3.61 mm design weighs
1.169802 kg. Independent endpoint feasibility can select a design that fails
an earlier route segment. Abstention is missing execution evidence, not a
measured physical failure. The archived labels describe synthetic simulation
checks. No hardware measurement, new plant execution or policy training
occurs in this retrospective selection.

Reproduce the decision and run the focused regressions with

```sh
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_micrometer_chain_choice
env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_micrometer_chain_choice.py
```
