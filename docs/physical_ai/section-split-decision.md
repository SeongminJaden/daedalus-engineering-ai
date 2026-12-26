# Section selection from spacer evidence

This consumer authenticates the compact section-transfer dataset, then uses the two spacer design rows and the common design inventory to seal one wall choice per budget. The selection function rejects evaluation rows, mixed fixtures and incomplete candidate rosters. It minimizes peak stress across commissioning and both marks, then mass, then wall identifier. Each receipt includes its inputs' digest and inclusive caps. The transfer scorer receives the sealed choice and cannot substitute a wall.

All scenarios require the original physical gates, complete mark evidence, 95 kPa maximum stress and 3.50 s from folded rest. The registered scenario allows 1.33 kg modeled forearm-plus-drive mass and 4 N·m requested torque. The light-mass scenario changes only the mass budget to 1.315 kg. The torque-reserve scenario changes only the torque cap to 3.90 N·m. The latter two budgets are retrospective sensitivity examples applied to existing data.

| Budget | Spacer choice | Manifold retrospective transfer | Shim-carrier prospective task record |
|---|---|---|---|
| Registered | 4.1 mm | Passed, 259.195 Pa stress reserve | Passed, 3,680.983 Pa reserve |
| Light mass | 4.0 mm | Failed by 1,361.246 Pa | Unknown; selected wall has no run |
| Torque reserve | Abstained | Abstained | Abstained; 4.1 mm would have passed here |

A transfer record preserves all source statuses and signed margins (cap minus observation), including null demand and elapsed time for the missing 4.0 mm shim-carrier episode. A stricter example budget never changes the frozen decision to take advantage of transfer outcomes. The best observed alternative is reported separately. Stress regret requires both candidates' complete evidence and a feasible chosen design. It is zero for the registered manifold comparison and unknown for shim carrier.

The manifold failure previously motivated redesign. The shim-carrier task was authored after design selection, while the two illustrative budget analyses were performed after both fixture archives existed. These groups share design-specific simulated commissioning and policy lineage. Only the registered decision previously received a prospective task test. The consumer adds no simulations or hardware evidence.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_section_split_decision`. Run `.venv/bin/python -m pytest -q tests/test_embodiment_section_split_decision.py`.
