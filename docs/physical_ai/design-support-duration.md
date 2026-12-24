# Doubling the execution time of design-specific policy commands

The [quarter-second tracking report](design-support-tracking.md) supplies the comparison and the six saved joint references. The alternative uses 500 ms with the same rest-to-rest quintic shape, seed, endpoint and Cartesian goal. At any matched fraction, the prescribed speed halves and acceleration falls to one quarter. The controller still updates at 32 Hz: sixteen torque commands replace eight. The matched rigid-body plant integrates eight explicit midpoint steps per command at 256 Hz. The feedback gains (36 and 12), the ±4 N·m torque cap and zero payload remain fixed across durations for all three designs.

The design decision requires both predeclared interpolation goals (497,147,4) and (505,154,−6) mm to pass with the same command method at a given duration. Per-goal limits are terminal error ≤1 mm, sampled root stress ≤100 kPa, and transverse forearm-tip displacement ≤0.5 µm. The third goal is the extrapolation control; all its original abstentions are retained and it is outside the two-goal completion criterion. Each trial starts independently from the same joint seed at rest. There is no standoff trajectory in the source.

The extended simulation recomputes each torque request from the current plant state and holds the clamped torque between updates. Equivalent-static beam loads are evaluated on both one-sided boundaries of each applied command. The stored original beam witnesses and original run digest identify the 250 ms control. These finite samples and illustrative constraints describe one time-scaling intervention on two synthetic interpolation goals. They do not establish a minimum duration, continuous structural maxima, vibration response, collision clearance or physical motor capability.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_design_support_duration /tmp/daedalus-design-support-tracking.json > /tmp/daedalus-design-support-duration.json
.venv/bin/python -m pytest -q tests/test_embodiment_design_support_duration.py
```

## Results

Only the short arm with its adapted policy passed both interpolation goals at 500 ms. No option passed both at 250 ms. All twelve upstream abstentions remain unexecuted.

| Design | Goal (mm) | 250 ms error (mm) | 500 ms error (mm) | Clipped updates / 16 | Peak stress at 500 ms (kPa) | Peak tip displacement at 500 ms (µm) | 500 ms result |
|---|---|---:|---:|---:|---:|---:|---|
| short | 497,147,4 | 1.886 | 0.990 | 0 | 75.499 | 0.2318 | pass |
| short | 505,154,-6 | 1.402 | 0.710 | 0 | 75.293 | 0.2318 | pass |
| nominal | 497,147,4 | 2.727 | 1.521 | 0 | 84.700 | 0.3293 | fail |
| nominal | 505,154,-6 | 2.274 | 1.202 | 0 | 84.100 | 0.3267 | fail |
| long | 497,147,4 | 6.129 | 2.060 | 0 | 95.126 | 0.4566 | fail |
| long | 505,154,-6 | 4.038 | 1.766 | 0 | 94.142 | 0.4513 | fail |

Input SHA-256 `84cb4d4a0d662a816f9254d552491feee419c544ee74157840b364916e9755c1`. Report SHA-256 `9f419030a7027257d89fb2c95b50d40ad18041d0ac14dc0289492474f96ad980`.
