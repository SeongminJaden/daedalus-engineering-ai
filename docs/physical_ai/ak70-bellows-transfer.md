# Bellows crown admission

The [experiment record](embodiment-ak70-bellows-transfer-v1.json) fixes a
synthetic bellows base at (420, 80, 25) mm, a 45 mm free height and a 15 mm
axial standoff. The resulting robot-base goal is (420, 80, 85) mm. The
geometry is a point target and does not model bellows deformation.

The nearest historical goal is 17.804494 mm away, below the registered
20 mm separation. Training goal and displacement gaps are 68.630572 and
44.666519 mm, both above the 4 mm threshold. The 3.70 N·m encoder choice
remains AK70, with the new task excluded before inference, IK or dynamics.
The 3.69 N·m choice remains abstained. Neither has a new motion outcome.

No replacement target was searched. This result identifies a benchmark
overlap and cannot establish physical transfer or task success.

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_bellows_transfer > /tmp/bellows.json
cmp /tmp/bellows.json docs/physical_ai/embodiment-ak70-bellows-transfer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_ak70_bellows_transfer.py
```

The record SHA-256 is
`2068bbbac6971cd579e1440470b71642ed9a4cc12702263f2896d56818abe156`.
