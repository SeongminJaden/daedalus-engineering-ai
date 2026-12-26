# Family-validated equivariant policy on the shim carrier

A scalar gain maps the Cartesian goal displacement to a command. Fit the gain
by least squares on 12 permitted synthetic terrace and dogleg transitions.
Each whole family is held out in turn to check the other family's fit. Both
folds recover gain 1.0 with zero residual on these ideal labels. The policy
abstains outside the observed 8.000–17.692 mm displacement range. Rotational
equivariance is imposed by the model class.

The [sequence receipt](embodiment-shim-equivariant-sequence-v1.json) evaluates
the 4.1 mm arm at 200 g from its commissioned release. Each issued command
is solved by IK and the achieved plant state is passed to the next leg.
Both marks pass the registered gates at 32 Hz control and 256 Hz plant
integration. Endpoint errors are 0.302 and 0.374 mm. Peak requested torque
is 3.900 N·m, peak sampled stress is 91.319 kPa and no commands clip.
Both traces match the deployed radial controller exactly. The earlier local
interpolator abstained at entry.

The shim data were excluded from fitting, but the known shim failure motivated
this policy choice. The evaluation is retrospective. The learned gain
reproduces the simple synthetic teacher and supplies no evidence of better
hardware performance or generalization to arbitrary tasks. Commissioning is
reused, and no hardware was measured. A new fixture and independently varied
teacher behavior are needed for a prospective test.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shim_equivariant_sequence
.venv/bin/python -m pytest -q tests/test_embodiment_shim_equivariant_sequence.py
```
