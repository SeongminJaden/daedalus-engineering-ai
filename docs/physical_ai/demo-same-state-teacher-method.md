# Teacher action from a clone-visited joint state

The [paired results](embodiment-demo-same-state-teacher-v1.json) isolate the immediate effect of changing the Cartesian command on the synthetic inspection-stair development task. At each positive-time authored waypoint (0.35, 0.80 and 1.35 s), restart from the frozen clone rollout's recorded pre-update joints. Replay the saved clone command and, independently, use the gain-one teacher command from that same pose. Apply identical deterministic IK and the same 0.05 rad per-joint increment cap. Discard both branches after the single update. The initial time has no movement budget.

Across the short, nominal and long forearms, four of nine updates met the 5 mm task tolerance under each action. No individual verdict changed. At 0.80 s the teacher reduced error by about 0.072 mm on the nominal arm and 0.074 mm on the long arm. All nine original clone requests lay outside the registered training displacement hull. This comparison uses archived extrapolated commands as controls. A gated clone would abstain. These results cover one synthetic development task and give no evidence about deployment, held-out performance or sustained teacher intervention.

Reproduce from the repository root with `python -m projects.manipulator.embodiment_demo_same_state_teacher`.
