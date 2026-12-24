# Signed TCP observation noise in the one-parameter length calibration

The [noiseless estimator](short-length-estimation.md) is held fixed. In the positive perturbation, the three fitting observations have 50 µm added along base-frame x, y and z respectively, in archived pose order. The check observation is shifted 50 µm along negative x. The second condition reverses all four vectors. Both actual arm lengths receive the same pattern and reversal. The perturbations are deterministic inputs chosen before computing the fit. They do not represent a measured noise distribution.

Each fit receives its three perturbed TCP positions and exact joint angles. The held-out pose is scored twice: once against the original clean position, measuring actual geometric prediction error in simulation, and once against the separately perturbed check observation. Neither check observation, task tracking outcome nor true offset enters the fit. The noiseless fit and nominal-model controls are reused from the pinned source.

The estimated geometry drives IK and inverse dynamics for the two unchanged gated task commands. Only calibration observations are perturbed; task-time FK observations, plant feedback and the actual plant and beam remain the same as in the clean study. Each accepted path starts independently at the verified new-start seed and has 625 ms, 32 Hz control, a 256 Hz plant and a ±4 N·m torque cap. A pass requires terminal error ≤1 mm, root stress ≤100 kPa and tip displacement ≤0.5 µm at the sampled controller boundaries. This is a controlled sensitivity test on two length offsets and one signed pattern. It does not establish statistical reliability, verified physical accuracy or continuous structural bounds.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_short_length_noise /tmp/daedalus-short-length-estimation.json > /tmp/daedalus-short-length-noise.json
.venv/bin/python -m pytest -q tests/test_embodiment_short_length_noise.py tests/test_embodiment_short_length_estimation.py
```

## Results

| Actual offset (mm) | Sign | Estimated offset (mm) | Clean check error (µm) | Perturbed check error (µm) | Goal 1 deadline error (mm) | Goal 2 deadline error (mm) |
|---:|---:|---:|---:|---:|---:|---:|
| -0.5 | 1 | -0.476471 | 23.529 | 72.561 | 0.749414 | 0.539168 |
| -0.5 | -1 | -0.523529 | 23.529 | 72.561 | 0.663964 | 0.447252 |
| +0.5 | 1 | +0.523529 | 23.529 | 72.561 | 0.769208 | 0.558151 |
| +0.5 | -1 | +0.476471 | 23.529 | 72.561 | 0.683804 | 0.466609 |

The length error was +23.529 µm under the positive perturbation and −23.529 µm under the reversal for each plant. Both signs passed all four tasks, compared with four of four for noiseless fitting and one of four for nominal geometry. Noisy-fit runs completed without clipping or stops. Their maximum sampled stress was 75.176 kPa and maximum sampled displacement was 0.2339 µm.

Report SHA-256 `98fb9a23ed753f6482b483fb7a23931c863d3ee8adea1bff77bdb9504b2baba0`.
