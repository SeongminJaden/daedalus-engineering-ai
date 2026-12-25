# Held-out fixture-edge inspection with the frozen octant adapter

The fixture family and its world-frame targets were fixed before inference. The upper lug is (458,192,29) mm, the lower lug is (441,169,12) mm and the far lug is (470,200,36) mm. All three are required. The evaluator loads the exact sealed octant checkpoint and its original parent. It rejects goal or achieved-start displacement overlap, within 10⁻¹² m per coordinate, against 73 distinct goals and 95 distinct displacements recovered from the pinned lineage. This includes original teacher examples, axis-permuted training examples, earlier requests and the reused development panel.

Each drive branches from its own verified commissioning release for each site. A supported command requires successful IK before the 500 ms, 32/256 Hz feedback replay with 125 g payload. An unchanged baseline command is simulated once and credited to both policy variants. Abstention leaves IK, trajectory and endpoint error unassessed. The catalog scalar and mass screens, 1 mm tracking deadline, 4 N·m cap, beam checks and sampled nonadjacent stock checks are unchanged.

| Drive | Upper lug error (mm) | Lower lug error (mm) | Far lug | Baseline | Octant |
|---|---:|---:|---|---:|---:|
| AK10-9 | 0.33491 | 0.39828 | Abstained | 2/3 | 2/3 |
| AK80-64 | 0.33121 | 0.39094 | Abstained | 2/3 | 2/3 |

The baseline already issued both near-lug commands. All four unique executions passed without clipping, and no execution occurred at the far lug. The octant extension added zero commands on this family. Neither drive is eligible for complete-fixture selection. These three authored points share the earlier arm geometry, commissioning protocol and controller; they provide no statistical estimate of field reliability or physical validation.

Reproduce with `.venv/bin/python -m projects.manipulator.embodiment_octant_fixture_edge`. Canonical report SHA-256 is `ba18775b0bedd10b64fe5f0eac21d6f89b1cfb0fc5c1cdebcd88f1e417a1b7f7`.
