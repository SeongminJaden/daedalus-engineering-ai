# Modular fixture admission

The [geometry planner](../../projects/manipulator/embodiment_fixture_lattice_admission.py)
screens a synthetic 5 × 5 mounting plate at four standoff heights. The
25 mm pitch and heights are fixed before screening. Each site is checked
against historical goals, training goals and displacements, overlap rules,
and the outer reach spheres of both commissioned designs.

| Standoff (mm) | Admitted sites |
| --- | ---: |
| 20 | 12 |
| 45 | 4 |
| 70 | 4 |
| 95 | 15 |

Of 100 sites, 35 pass both designs' geometric screen. All 65 rejections
violate historical goal spacing, and one also violates training-displacement
spacing. The fixed minimax travel rule recommends (475, 220, 20) mm in the
arm-base frame. Its worst straight-line travel is 47.039 mm and its nearest
historical goal is 21.213 mm away.

The [registration and full screening record](embodiment-fixture-lattice-admission-v1.json)
pins the exclusion banks and release states. No policy was queried and no
dynamics ran. An outer reach sphere is only a necessary condition for
reachability. IK, collision-free travel, policy support, actuator loads and
task success remain unassessed. Freeze the recommended datum and protocol
before evaluating policies. Preserve any subsequent abstentions without
substituting another site.

Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_fixture_lattice_admission`.
