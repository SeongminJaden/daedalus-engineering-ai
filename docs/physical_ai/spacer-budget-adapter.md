# Budget-conditioned design and timing adapter

This pilot learns a discrete decision from four synthetic budget contexts for the 200 g disjoint-spacer episode. Its inputs are deadline in seconds, peak stress limit in pascals and peak requested torque limit in newton-metres. Its label is the archived mass-first, time-second selector's choice of wall/controller and mark duration, or abstention. The fit reads only four training rows. It stores those examples and their feature ranges in a versioned, hashed nearest-neighbor model. Prediction minimizes squared range-normalized distance, breaks ties by declared training order and abstains outside the training ranges. No model parameter uses a test label, trace or oracle result.

In training order the rows are registered / 3.50 s, stress reserve / 3.75 s, torque reserve / 3.50 s and joint reserves / 3.75 s. The complementary four unique contexts are reserved for scoring. Train and test reuse the same archived physical episodes, geometry, payload, policy and targets. This split tests interpolation across combinations of budget levels. It does not test transfer to new hardware, movements or task families.

Before any option is admitted, its full commissioning and ordered mark evidence is matched by identity and digest and rescored under the requested inclusive caps. Missing evidence yields an abstention; altered evidence is rejected. The gate inspects only the predicted option. The full exact selector runs separately afterward to score the result. The adapter issues no joint command and this study executes no new simulation.

| Evaluation context | Raw prediction | Verified result | Exact choice |
|---|---|---|---|
| Registered / 3.75 s | Corrected 3.9 mm / 16 ticks | Admitted | Corrected 3.9 mm / 16 ticks |
| Stress reserve / 3.50 s | Corrected 3.9 mm / 16 ticks | Rejected, 0.534 kPa above 95 kPa | Nominal 4.0 mm / 16 ticks |
| Torque reserve / 3.75 s | Abstain | Abstain | No feasible option |
| Joint reserves / 3.50 s | Abstain | Abstain | No feasible option |

The gated adapter matched three of four selector decisions. It admitted one of two contexts with a feasible option and admitted zero violations. The sole admitted choice has zero mass regret and zero time difference. Abstention regret remains unquantified; the missed feasible opportunity is recorded separately. The training split contains no nominal 4 mm choice label, which a nearest-neighbor predictor cannot emit. All nearest-context ties and observed signed margins are retained.

Regenerate with `.venv/bin/python -m projects.manipulator.embodiment_spacer_budget_adapter`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_spacer_budget_adapter.py`.
