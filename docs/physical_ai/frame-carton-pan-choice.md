# Deadline-conditioned carton and pan selection

The [source-bound decision](embodiment-frame-carton-pan-choice-v1.json) compares two arm designs and two radial policies over an ordered carton-to-pan route. The consumer checks mass, policy admission, task gates, trace continuity and separate task deadlines. It selects only an observed eligible pair.

At a 1.00 s carton deadline and 1.00 s pan deadline, no registered option qualifies. The adapted short arm needs the recorded 1.25 s carton execution. At 1.25 s and 1.00 s it selects the short arm with the adapted policy, for 2.25 s total. The nominal arm's modeled mass of 1.209052 kg exceeds the 1.2 kg cap. The frozen short-arm policy abstains on the carton.

The pan command is shared only at the achieved adapted carton state. This does not establish a complete frozen-policy route. The nominal arm has no recorded route dynamics. The decision reuses three existing simulation traces and performs no new motion simulation or training. Results are synthetic, with no physical measurement.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_carton_pan_choice
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_carton_pan_choice.py
```

The next experiment should test a separately registered task or reset with the selected design and policy, retaining the achieved-state handoff and the same physical gates.
