# Trend and residual policy comparison

The [offline experiment](embodiment-trend-residual-policy-v1.json) fits a
scalar displacement gain on the same 32 authorized synthetic training labels
as the frozen Gaussian kernel. The existing kernel is fitted to the remaining
residual. The training roster, kernel width, regularization and support radius
are fixed before evaluation files are opened.

The fitted gain is one. It explains all training labels, so the residual
kernel learns no additional signal. All 18 cap-plunger teacher lessons and
both dowel-gauge requests pass the 4 mm exclusion checks. Mean command error
for the frozen kernel is 0.519 mm and 0.175 mm respectively. The adapted
policy and the radial control both reach numerical zero on these references.

The evaluation groups were excluded from coefficient fitting, but were
studied previously. The dowel references are desired geometric displacements
from a shared archived release. There is no demonstrated advantage over the
radial control and no new dynamic, structural or hardware result. A future
test needs independently acquired tasks with a nontrivial teacher.

```sh
.venv/bin/python -m projects.manipulator.embodiment_trend_residual_policy > /tmp/trend-policy.json
cmp /tmp/trend-policy.json docs/physical_ai/embodiment-trend-residual-policy-v1.json
```
