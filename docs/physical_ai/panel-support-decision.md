# Selecting a common design and command method across two development tasks

At a symmetric 4 N·m controller cap, the nominal arm with the deterministic teacher was the only fully assessed option that met the limits on all three goals. At 3 N·m the feasible set was empty. All three teacher options passed both authored panel corners at both caps. Their support-informed goal determined eligibility.

| Design with teacher | Support goal result at 4 N·m | Worst task error (mm) | Worst root stress (kPa) | Worst tip displacement (µm) |
|---|---|---:|---:|---:|
| Short | Tracking exceeded 1 mm | 1.4843 | 93.872 | 0.2791 |
| Nominal | Passed all limits | 0.8933 | 97.622 | 0.3602 |
| Long | Stress exceeded 100 kPa | 0.3523 | 101.489 | 0.4712 |

Each option keeps one design, command method and controller cap across all goals. The two fixed panel corners and the long-anchor support-informed station remain separate records. Eligibility requires two panel passes and one support pass. A goal passes when terminal tracking error ≤1 mm, sampled stress ≤100 kPa and sampled displacement ≤0.5 µm. Missing paths leave the option unassessed and each observed success or failure remains visible. Frozen and gain-adapted clones abstained at both panel corners for every design; neither clone has the coverage needed for selection. Teacher outcomes remain separate.

Within each cap, the evaluator minimizes the worst value across the three goals for each of the three metrics. Among feasible options, dominance requires being at least as good on all metrics and strictly better on one. Ties are preserved. The objectives may peak at different times or goals. The scenario uses two synthetic development task groups and finite equivalent-static beam samples. The evidence supplies neither a material allowable nor a hardware rating.

## Reproduction

Use the [support-station report](clone-gain-tracking-beam.md) and the [panel report](panel-tracking-beam.md) from their stated reproduction commands. The decision reads them offline and verifies their file hashes and common policy, adapter, checkpoint, split, reference and design identities.

```sh
.venv/bin/python -m projects.manipulator.embodiment_panel_support_decision /tmp/daedalus-clone-gain-tracking-beam.json /tmp/daedalus-panel-tracking-beam.json > /tmp/daedalus-panel-support-decision.json
.venv/bin/python -m pytest -q tests/test_embodiment_panel_support_decision.py
```

Report SHA-256 `747a6eeb1251d3e94c786d6dd587ceea9db817f6da345e3e0289f3a00093835a`.
