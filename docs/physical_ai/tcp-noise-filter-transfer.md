# Causal TCP error filtering under a new noise sequence

The [paired report](embodiment-tcp-noise-filter-transfer-v1.json) evaluates
a fixed two-sample mean after the torque failure in the
[development noise trial](tcp-feedback-noise.md). The first tick passes
through unchanged. Subsequent ticks average the current and previous signed
reference-minus-measured TCP error. Joint posture, velocity and feedforward
terms remain unfiltered.

Both runs use the same AK70 plant, achieved release, 100 g payload, 64 ticks
at 32 Hz and Gaussian noise sequence with seed 8117. The filter was fixed
before this sequence was evaluated. No parameters were fitted to the result.

| Condition | Final error | Peak requested torque | Peak stress |
| --- | ---: | ---: | ---: |
| Unfiltered | 0.614 mm | 3.722284 N·m | 87.238 kPa |
| Two-sample mean | 0.587 mm | 3.709916 N·m | 86.703 kPa |

Torque is the only failed gate in both runs. The filtered peak remains
0.009916 N·m above the 3.700 N·m cap. Neither run clips commands.
The reused task and one new noise sequence do not establish a failure
probability, generalization across tasks or installed performance.

```sh
.venv/bin/python -m projects.manipulator.embodiment_tcp_noise_filter_transfer > /tmp/filter.json
cmp /tmp/filter.json docs/physical_ai/embodiment-tcp-noise-filter-transfer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_tcp_noise_filter_transfer.py
```

Report SHA-256 `7b42fb0189e67e1fc9b416a0a0050e0d78c28cad324b67f1219c516c0296218e`.
