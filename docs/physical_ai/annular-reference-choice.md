# Selecting an indexing design and reference

The [selector](../../projects/manipulator/embodiment_annular_reference_choice.py)
compares two forearms and two controller references using the pinned
[station transition](annular-station-index.md) and
[arc replay](annular-arc-replay.md). It checks trace hashes, state handoffs,
gate rosters and sample coverage before comparing index-phase metrics.
The [decision receipt](embodiment-annular-reference-choice-v1.json)
preserves each option, its margins and missing evidence.

The example minimizes feasible arm mass, then the number of reference
segments. Under a 3.70 N·m requested-torque cap, 92 kPa stress cap and 1 mm
endpoint cap, the 125.462 mm arm with a single endpoint reference is selected.
Adding a 0.50 mm sampled arc cap selects the same arm with four segments.
It reaches 0.395 mm maximum sampled arc deviation, 3.477 N·m and 77.879 kPa.
A 3.46 N·m torque cap or 77.5 kPa stress cap with the arc requirement leaves
no passing option.

These decisions reuse one selected simulated station and its 65 controller
samples. Caps apply after the verified station hold. The selector does not
establish continuous clearance, hardware performance or success on other
stations. Missing metrics remain unknown and cannot qualify an option.

```sh
.venv/bin/python -m projects.manipulator.embodiment_annular_reference_choice > /tmp/annular-reference-choice.json
cmp /tmp/annular-reference-choice.json docs/physical_ai/embodiment-annular-reference-choice-v1.json
```
