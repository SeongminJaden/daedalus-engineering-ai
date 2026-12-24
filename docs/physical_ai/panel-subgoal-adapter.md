# Can supported intermediate commands close the panel standoff?

**None of the 11 recorded training displacement vectors moved the predicted endpoint closer to a panel corner from its 5 mm standoff.** Across four corners and three forearm lengths, the best candidate still predicted a 6.995–7.000 mm error, versus 5.000–5.005 mm at the actual starting states. The deterministic supervisor therefore issued zero commands in all twelve cases and no arm met the 1 mm goal. The earlier gain-one teacher reached all twelve from these same states.

The comparison uses the [authored panel study](authored-panel-standoff.md) unchanged. It retains each prepared joint state, original target, pair ID, initial request and original gate decision. The supervisor’s candidate vectors are the lexicographically sorted unique displacements in the pinned training-only archive. Some vectors differ only by floating-point representation. No weights are changed or fitted to the panel. The panel remains a reused synthetic development task.

At each actual FK state, the supervisor first requests the original goal through the unchanged gate. If it abstains, the supervisor scores each candidate endpoint (current TCP plus training displacement) against the original goal. It can propose a new intermediate target only if that target reduces predicted Euclidean error by more than 10⁻¹² m. The intermediate request goes through the same gate; any issued clone command uses the same deterministic position IK. The original corner remains the scoring target throughout. The process stops on goal attainment, failed gate or IK, lack of predicted or achieved progress, or three issued actions.

On the panel the training vector that came closest was approximately +12 mm along base X. It overshot the corner by roughly 7 mm. No intermediate request was sent and no clone endpoint was executed. An isolated 16 mm software control exercises the issued-intermediate branch with the real gate, clone and IK. It is excluded from the panel results. The panel outcome describes this finite candidate bank and descent rule; it does not establish impossibility for other supervisors or waypoint paths.

```sh
.venv/bin/python -m projects.manipulator.embodiment_panel_subgoal_adapter
.venv/bin/python -m pytest -q tests/test_embodiment_panel_subgoal_adapter.py
```

Parent SHA-256: `619e4e5cbfb7dffa1bb514c7d3d5ee0d33aabef0f6aa74582269a5d60a0aebbc`. Supervisor rule SHA-256: `7790c7f7fd02595c8accdc684710fda21784e88d438dbdbf5640dd4d8912bb0c`. Report SHA-256: `d7d0afe6ba1a40b5f37233a488275eee1a78d1d4014c42b65b84474c4372d609`.
