# Paired length-calibration evaluation dataset

[Download the versioned JSON dataset](embodiment-length-noise-evaluation-v1.json). The eight rows cover two actual forearm lengths, two opposite signs of one deterministic calibration-noise pattern, and two independent point goals. This export contains synthetic evaluation results. Its eight successful outcomes represent repeated conditions on one authored task, with a single split group. They are unsuitable as eight independent demonstrations or for splitting individual rows between training and testing.

Each row includes its actual forearm geometry, mass and material; design and frozen-policy digests; estimated geometry and fit; fitting-observation digest; held-out calibration residuals; goal, request and gated command; outcome, clipping, termination and peak demand. Clock, seed, command cap, sampling limits and payload are common fields. Dimensions use metres, joint positions radians, time seconds, stress pascals and torque newton-metres. The clean-fit and nominal-model comparison records include status, terminal error, source pointer and run digest. Full sampled arrays stay in their original reports. A row's source pointer is relative to the signed-noise report; its two control pointers are relative to the noiseless report. SHA-256 of a file is calculated on its exact bytes. Nested run and trace digests use sorted-key JSON with compact separators.

The authoritative task identity is the [new-start source](design-support-new-start.md), with split `pilot_new_start_test` and the two required goal coordinates copied directly. The calibration check pose was excluded from fitting and is separate from those two tracking goals. The older generic split and goal digest inherited inside the noise report's protocol are superseded by the actual task identity. The signed perturbations supply neither measured noise statistics nor independent hardware trials.

## Reproduce and verify

Provide the exact four reports from [signed-noise calibration](short-length-noise.md), [noiseless calibration](short-length-estimation.md), [length transfer](short-length-transfer.md) and [the new starting posture](design-support-new-start.md), in that order:

```sh
.venv/bin/python -m projects.manipulator.embodiment_length_noise_dataset /tmp/daedalus-short-length-noise.json /tmp/daedalus-short-length-estimation.json /tmp/daedalus-short-length-transfer.json /tmp/daedalus-design-support-new-start.json > /tmp/daedalus-length-noise-dataset.json
.venv/bin/python -m projects.manipulator.embodiment_length_noise_dataset /tmp/daedalus-short-length-noise.json /tmp/daedalus-short-length-estimation.json /tmp/daedalus-short-length-transfer.json /tmp/daedalus-design-support-new-start.json --verify docs/physical_ai/embodiment-length-noise-evaluation-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_length_noise_dataset.py
```

The validator reconstructs the complete expected dataset from four pinned source files, checks the eight-key roster and compares all fields. It rejects duplicate or missing conditions, altered evidence, split relabeling and unsupported use claims. The packaged JSON is 28,897 bytes. SHA-256 `8237b7ca89837f5a4b748d73e786ae6a4015377b9006e5665ba5067b3b48ab1f`.
