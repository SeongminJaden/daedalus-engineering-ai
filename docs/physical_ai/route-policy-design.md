# Policy-conditioned design selection for a continuous route

The [decision record](embodiment-route-policy-design-v1.json) compares the short and nominal arms with frozen radial and regression policies on the registered 150 g label-roll to drain-collar route. It requires both 64-tick movements to have passed all modeled gates, with an achieved release and a continuous state handoff. Among eligible routes it selects the lowest modeled mass.

Only the short arm with radial policy qualifies, at 1.165652 kg. The archived movements have 0.357 and 0.555 mm terminal tracking errors. The regression command misses the first goal by 0.789 mm against a 0.100 mm static position gate, so the second movement is blocked. The nominal arm is 1.209052 kg against a 1.200 kg cap and has no verified route release.

The separate [drain diagnostic](learned-drain-replay.md) starts from the radial first movement. Its 8.968 mm regression error cannot be treated as a continuous regression route. This decision reuses synthetic development evidence, with no new dynamic rollout, policy fitting or hardware validation.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_route_policy_design
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_route_policy_design.py
```
