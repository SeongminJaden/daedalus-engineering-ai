# Policy transfer across fixed standoff strata

The [paired study](../../projects/manipulator/embodiment_stratified_lattice_transfer.py)
selects one datum at each of two predeclared standoff heights, 45 and
95 mm. Selection uses the shortest worst Cartesian travel across both
commissioned releases, with the historical and training exclusions.
Both selections are sealed before either policy is queried. No replacement
or training is permitted.

At 45 mm, 4 of 25 sites passed geometry screening. The selected datum
(500, 170, 45) mm received the same calibration-cube command from both
policies. The forecasts withheld execution on both designs because of
stress and torque limits. No dynamic outcome was measured.

At 95 mm, 15 of 25 sites passed. The selected datum (450, 195, 95) mm
was outside the frozen policy's support on both designs. The sealed combined
adapter issued a command on each design.

| Wall | Peak torque | Peak stress | Terminal error | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| 3.59 mm | 3.529830 N·m | 91.211017 kPa | 0.222733 mm | 51.760564 mm |
| 3.61 mm | 3.533806 N·m | 90.851789 kPa | 0.222728 mm | 51.760565 mm |

Both combined-policy simulations passed the registered gates at 150 g
and 64 ticks with zero clipped commands. The frozen-policy abstentions
have unknown physical outcomes. This demonstrates an additional issued
and feasible synthetic command on the selected stratum. It does not
establish a physical failure of the frozen policy.

The [execution record](embodiment-stratified-lattice-transfer-v1.json)
retains all eight design-policy-site cells, including withheld and
abstained states. Two unique plant simulations ran. The fixture strata
were selected exploratorily from an existing lattice and share development
commissioning releases. No independent population or hardware performance
is established.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_stratified_lattice_transfer`.
