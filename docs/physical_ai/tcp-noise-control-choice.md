# Selecting a controller under a torque constraint

The [decision record](embodiment-tcp-noise-control-choice-v1.json) compares
unfiltered feedback and the fixed two-sample TCP error mean on development
noise seed 8111. Only candidates passing every registered gate are eligible.
The selector minimizes peak requested torque among eligible candidates and
abstains when none qualifies. Its decision is sealed before the archived
seed-8117 results are read for scoring.

| Noise seed | Unfiltered peak | Filtered peak |
| --- | ---: | ---: |
| 8111, development | 3.707958 N·m | 3.708015 N·m |
| 8117, retrospective transfer | 3.722284 N·m | 3.709916 N·m |

All four observed runs fail the 3.700 N·m torque gate alone. The selector
abstains and the selected transfer outcome is null. Filtering reduces peak
torque on the transfer seed and slightly increases it on the development seed.
Only the filtered development trajectory is new. The two seeds share the
same AK70, 100 g release and encoder task. This is a retrospective noise split
and gives no independent task or hardware validation.

```sh
.venv/bin/python -m projects.manipulator.embodiment_tcp_noise_control_choice > /tmp/choice.json
cmp /tmp/choice.json docs/physical_ai/embodiment-tcp-noise-control-choice-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_tcp_noise_control_choice.py
```

Report SHA-256 `71a838af0261cc1c3a93a574d5009734be752fb8ab647d35127c5037354773ac`.
