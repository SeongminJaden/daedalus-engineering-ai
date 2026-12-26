# Demand correction across forearm sections

The [study](../../projects/manipulator/embodiment_aspect_gate_calibration.py)
commissions three 32-tick positive-axis jogs on the 50 × 70 × 3.5 mm
forearm. It fits nonnegative peak-demand residual offsets on those jogs
alone and compares them with the frozen 40 × 80 mm calibration. Both models
are scored on the same four archived guide-rail marks.

The native stress offset is 102.252 Pa. On the lighter arm's upper mark,
the original forecast had +0.307 Pa of reserve. The native correction gives
−101.945 Pa and withholds the command. The archived simulation reached
92,300.154 Pa against a 92,000 Pa cap. Both corrections allow all three
observed successes and withhold the one failure. The uncorrected gate allows
all four. The native correction does not bound the 300.461 Pa underprediction.

The [report](embodiment-aspect-gate-calibration-v1.json) retains traces,
source hashes, model offsets and per-mark decisions. This is retrospective
classification of reused outcomes. No new gated rollout or prospective
validation was performed. Three jogs do not establish a safety bound.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_aspect_gate_calibration
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_embodiment_aspect_gate_calibration.py
```
