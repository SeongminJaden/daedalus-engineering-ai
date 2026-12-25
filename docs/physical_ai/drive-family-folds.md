# Leaving one fixture family out of drive selection

The recorded families are faceplate (two marks), tooling balls (two), gasket seat (three) and focus ladder (two). In each of four folds, the selection function receives only the other three families’ observations and fixed candidate identities. A candidate needs a complete episode meeting every physical gate and inclusive scenario cap on each development family. Choose minimum drive-plus-forearm mass, prefer frozen-only policy on a mass tie and finally sort by candidate ID. Seal the development evidence, budgets and choice before scoring the held-out family. Schema validation verifies pinned sources, and the join rejects changes to arm, policy, mass, rotor inertia, release hash or commissioning traces.

| Scenario | Choice on each three-family development split | Eligible held-out outcomes |
|---|---|---|
| Registered (1.30 kg, 4 N·m, 100 kPa) | AK80 adapted | 4/4 families, 9/9 marks |
| 1.20 kg mass cap | AK80 adapted | 4/4 families, 9/9 marks |
| 3.50 N·m torque cap | AK10 adapted | 4/4 families, 9/9 marks |
| 87 kPa stress cap | No choice in all four folds | No selected outcome to score |
| 3.20 N·m torque cap | No choice in all four folds | No selected outcome to score |

The archive retains scores for the individual development candidates, including faceplate baseline abstentions and blocked successors. Frozen-only episodes are missing on gasket and focus ladder; a missing episode has a known required denominator and unknown passed count. No other policy’s trace fills it. In the twelve fold/scenario combinations with a choice, the held-out family passed. The remaining eight combinations abstained at selection. Scenario counts reuse the same observed traces.

This is a retrospective sensitivity check on previously observed synthetic tasks. Within a drive the commissioning start and its traces are shared between families; this assesses family separation conditional on the registered starts. The archived policies are unchanged. No independent deployment, physical qualification or statistical estimate of future success is supplied.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_drive_family_folds`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_drive_family_folds.py`. The leakage regression changes a held-out observed torque across its cap and removes the held-out episode: only the held-out score changes, while the development decision hash stays fixed.
