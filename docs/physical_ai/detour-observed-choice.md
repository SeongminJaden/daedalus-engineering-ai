# Selecting an observed detour design and reference under explicit constraints

The [decision report](embodiment-detour-observed-choice-v1.json) consumes the [paired episode package](detour-episodes.md). The reader verifies the pinned JSONL and manifest, and reproduces both from their registered source hashes. A query requires an exact task/seed group and payload in kg. A missing payload returns no candidates. A provenance or group mismatch is an error. The deadline is the latest permitted completion time in seconds; earlier recorded schedules qualify for screening.

Each executed phase must have completed, met the requested tracking error, maximum absolute requested torque, stress, displacement and minimum stock gap bounds, and recorded zero clipped updates and zero nonadjacent stock failures. Bounds are inclusive. A zero gap budget still requires positive separation according to the original CAD classifications. Historical hold release is an execution prerequisite. Changing caller limits cannot unblock a recorded stop or missing phase. Missing limits or measurements remain unassessed and ineligible for ranking; any known failure remains visible. Eligible episodes rank by earliest observed completion and then lowest peak requested torque, retaining ties. Candidate identity includes design and joint reference.

At the common 4.625 s latest deadline, the demonstrated budgets are 1 mm tracking, 4 N·m requested torque, 100 kPa root stress, 0.5 µm tip displacement and positive sampled nonadjacent clearance. The one observed zero-load nominal episode passes and ends at 4.000 s. All three 125 g episodes exceed the first-leg torque and stress limits. The nominal episodes also fail first-leg displacement and second-leg stress; the two slower episodes have sampled stock overlaps. The 250 g query has no observations. All records share one synthetic route/seed group. The result supplies neither continuous clearance nor hardware or material qualification.

To evaluate a caller scenario, save a JSON query such as:

```json
{"group_id":"8643de4548b108dc4751e7c1f061626b068f4752fe49e1e4b7bc2b05982e7523","payload_kg":0.125,"deadline_s":4.625,"budgets":{"tracking_m":0.001,"requested_nm":4,"stress_pa":100000,"displacement_m":0.0000005,"min_gap_mm":0}}
```

```sh
.venv/bin/python -m projects.manipulator.embodiment_detour_observed_choice --query /tmp/query.json
.venv/bin/python -m projects.manipulator.embodiment_detour_observed_choice > /tmp/detour-choice.json
cmp /tmp/detour-choice.json docs/physical_ai/embodiment-detour-observed-choice-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_detour_observed_choice.py
```
