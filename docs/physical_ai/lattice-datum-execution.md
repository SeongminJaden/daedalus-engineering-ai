# Paired simulation at the registered fixture datum

The [execution study](../../projects/manipulator/embodiment_lattice_datum_execution.py)
uses the sole recommendation of the [geometry-only admission study](fixture-lattice-admission.md).
It freezes (475, 220, 20) mm in the arm-base frame before inference and
rejects substitutions. Both designs start at their own commissioned yaw
release. The 150 g task uses 64 ticks at the registered rates.

| Wall | Peak requested torque | Peak modeled stress | Terminal error | Minimum sampled gap |
| --- | ---: | ---: | ---: | ---: |
| 3.59 mm | 3.560635 N·m | 90.990516 kPa | 0.315750 mm | 51.763780 mm |
| 3.61 mm | 3.564596 N·m | 90.629984 kPa | 0.315750 mm | 51.763781 mm |

Both simulations passed the registered gates with zero clipped commands.
The frozen and combined methods issued the same calibration-cube command
on each arm. Four design-policy cells therefore share two distinct plant
runs. The combined fallback's physical benefit remains unmeasured.

The [execution record](embodiment-lattice-datum-execution-v1.json) retains
release identities, commands and trace hashes. The datum was selected
using the same commissioned releases and a fixed geometric criterion.
This is a conditional synthetic result. It does not establish performance
on an independently sampled task distribution or on hardware.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_lattice_datum_execution`.
