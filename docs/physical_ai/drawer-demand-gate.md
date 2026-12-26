# Prospective demand screening on a service drawer

The [demand gate](../../projects/manipulator/embodiment_drawer_demand_gate.py)
screens two independent service-drawer marks under the frozen selected arm
and cable-comb adapter. It evaluates the prescribed joint reference at 33
points using the existing payload, reflected inertia and beam model. It
withholds commands that exceed the fixed torque, stress or displacement caps.
Ungated counterfactuals are simulated separately for comparison.

| Mark | Forecast stress | Simulated stress | Peak requested torque | Terminal error |
| --- | --- | --- | --- | --- |
| 1 | 98.910 kPa | 100.635 kPa | 3.843 N·m | 1.234 mm |
| 2 | 97.462 kPa | 98.706 kPa | 3.692 N·m | 1.190 mm |

Both commands were withheld. Both ungated trials exceeded the 92 kPa
stress cap and the 1 mm tracking limit. The gate avoided two failed
attempts and completed zero tasks. The [report](embodiment-drawer-demand-gate-v1.json)
retains the forecast samples, counterfactual traces and historical spacing.

The forecast assumes exact reference tracking and samples only the prescribed
motion. It does not certify feedback demand, swept clearance or hardware
safety. This fixture contains no successful ungated trial, so false
withholding and useful completion rates remain unmeasured.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_drawer_demand_gate
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_drawer_demand_gate.py
```
