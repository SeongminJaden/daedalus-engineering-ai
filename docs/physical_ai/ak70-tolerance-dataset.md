# Paired tolerance evaluation dataset

The [versioned export](embodiment-ak70-tolerance-dataset-v1.json) packages
six synthetic closed-loop task episodes across three forearm lengths and
two tasks at 120 g. Inputs identify geometry, section, material, drive,
payload, frozen policy, goal, seed rule, clock and commissioned release.
Outputs retain commands, simulation checks, metrics and source trace pointers.
Three commissioning records are shared by the task episodes. Four budget
decisions reuse these observations and are not additional executions.

All records belong to one retrospective evaluation group. The related
lengths and tasks must stay together. The cohort supplies no independent
training, validation or held-out split and contains no hardware labels.
Unobserved outcomes retain null dynamic labels. The strict reader verifies
the pinned source archives, group membership and full exported content.

```sh
.venv/bin/python -m projects.manipulator.embodiment_ak70_tolerance_dataset > /tmp/tolerance-dataset.json
cmp /tmp/tolerance-dataset.json docs/physical_ai/embodiment-ak70-tolerance-dataset-v1.json
.venv/bin/python - <<'PY'
from projects.manipulator.embodiment_ak70_tolerance_dataset import read_dataset
d = read_dataset("/tmp/tolerance-dataset.json")
print(len(d["episodes"]), len(d["commissioning"]))
PY
```
