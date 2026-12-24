# Closed-loop tracking of issued design-specific endpoints

This study applies the same rigid tracking controller to the six issued commands from the [training-support expansion pilot](design-support-expansion.md). Each design and method starts from the parent report's fixed joint seed with zero velocity. The support-expansion pilot used the FK observation at that seed directly; there was no standoff preparation trajectory. Each goal is an independent trial. All nine frozen baseline requests and the three adapted requests for the extrapolation control retained their abstentions. The evaluator reads saved commands and IK endpoints without fitting a model or querying the learned policy.

Each available path uses a rest-to-rest 250 ms joint quintic between its saved seed and endpoint. The 32 Hz tracking controller uses proportional and derivative gains of 36 and 12 and clips each applied joint torque at ±4 N·m. The 256 Hz explicit midpoint plant includes the matched arm design and zero payload. A 1 mm terminal tracking check compares the achieved TCP with the original Cartesian goal. The equivalent-static clamped forearm calculation uses achieved position, velocity and forward-dynamics acceleration under the applied torque. Sixteen one-sided boundary evaluations per completed run capture changes across command updates. The inclusive illustrative limits are 100 kPa root stress and 0.5 µm forearm-tip displacement.

## Reproduction

```sh
.venv/bin/python -m projects.manipulator.embodiment_design_support_tracking /tmp/daedalus-design-support-expansion.json > /tmp/daedalus-design-support-tracking.json
.venv/bin/python -m pytest -q tests/test_embodiment_design_support_tracking.py
```

Generate the input using the linked support-expansion method. These are synthetic tracking-controller results at one duration, cap and integration grid. The learned adapter issued one command per accepted request. Tracking feedback came from the joint controller. The structural estimates omit vibrations and between-update peaks; hardware feasibility and clearance are unassessed.

## Achieved results

| Design | Goal (mm) | Terminal error (mm) | Clipped updates / 8 | Peak stress (kPa) | Peak displacement (µm) | Combined result |
|---|---|---:|---:|---:|---:|---|
| short | 497,147,4 | 1.886 | 0 | 84.225 | 0.2470 | fail |
| short | 505,154,-6 | 1.402 | 0 | 81.969 | 0.2383 | fail |
| nominal | 497,147,4 | 2.727 | 0 | 98.733 | 0.3670 | fail |
| nominal | 505,154,-6 | 2.274 | 0 | 95.674 | 0.3528 | fail |
| long | 497,147,4 | 6.129 | 3 | 114.043 | 0.5424 | fail |
| long | 505,154,-6 | 4.038 | 2 | 110.986 | 0.5175 | fail |

Input SHA-256 `2a8726885979aa496b86b719d096fca6e5a0add2a398afd40817c2b895809975`. Output SHA-256 `84cb4d4a0d662a816f9254d552491feee419c544ee74157840b364916e9755c1`.
