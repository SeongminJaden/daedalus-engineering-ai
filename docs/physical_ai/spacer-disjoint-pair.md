# Prospective second spacer-corner pair

The eight base-frame grid corners, lexicographic order of the 56 distinct ordered pairs, 8–20 mm span and training/diagnostic geometry exclusions are inherited from the first spacer protocol. The exclusion bank is extended with the first pair's two executed goals and eight unique actual request displacements across its 12-, 16- and 20-tick studies. Only goal and request geometry enter that extension. Prior screening of an unexecuted corner is retained as geometric evidence. No tracking, stress, clearance or policy outcome ranks the candidates.

The selector checks each first request from both previously achieved commissioning releases and each second request from the ideal first goal. Sixteen pairs remain geometrically eligible. Before issuing commands it seals the roster and the first eligible pair, (444, 174, 36) to (444, 187, 27) mm. Each arm then runs with 150 g, the frozen policy and 16 ticks per mark. The second request is checked again at the first mark's actual terminal state, with velocity and reference carried forward.

| Arm | Mark 1 / mark 2 error (mm) | Peak requested torque (N·m) | Peak stress (kPa) | Minimum sampled gap (mm) |
|---|---:|---:|---:|---:|
| Corrected 3.9 mm | 0.321 / 0.475 | 3.658 | 87.435 | 49.727 |
| Nominal 4.0 mm | 0.320 / 0.477 | 3.678 | 85.938 | 49.726 |

Both designs used the frozen octant branch for the first mark and the frozen radial branch for the second. All four executions passed the registered gates with zero clipping. The two marks took 1.0 s per design from release. The remaining 54 ordered pairs have no execution evidence across the two spacer-pair studies.

These two goals had no prior spacer execution. This is a prospective pair-level evaluation conditioned on geometric eligibility within an already studied fixture. It shares commissioning releases, training bank and controller models with the first pair. It supplies no independent fixture-family or hardware validation.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_disjoint_pair`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_disjoint_pair.py`.
