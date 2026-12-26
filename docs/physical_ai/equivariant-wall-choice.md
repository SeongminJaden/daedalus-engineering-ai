# Wall selection under a frozen equivariant policy

The [decision receipt](embodiment-equivariant-wall-choice-v1.json) compares
4.0 and 4.1 mm forearm walls on the reused manifold task at 200 g. For each
design, the policy must issue exactly the archived command at every achieved
state before the corresponding trace may be reused. Stock identity, trace
hash and gate records are checked. This is an exact-command evidence replay,
with no new plant integration.

| Wall | Forearm + drive mass | Peak requested torque | Peak sampled stress | Decision |
|---|---:|---:|---:|---|
| 4.0 mm | 1.3119 kg | 3.942 N·m | 96.361 kPa | Exceeds 95 kPa |
| 4.1 mm | 1.3201 kg | 3.962 N·m | 94.741 kPa | Passes caps |

The sealed decision selects 4.1 mm with 0.259 kPa stress margin and zero
deadline margin. The previously evaluated reed-switch fixture passes its
first mark with that wall, then the training-separation rule excludes the
second. Full-route transfer is unknown and the 4.0 mm reed-switch run is
missing. On spacer, both policies abstain at entry, so archived physical
metrics cannot be credited to this policy.

The manifold evidence was reused to select the wall, and the reed-switch
outcome was already observed. This is a retrospective decision audit. No
hardware measurements or new design-specific trajectories are claimed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_equivariant_wall_choice
.venv/bin/python -m pytest -q tests/test_embodiment_equivariant_wall_choice.py
```
