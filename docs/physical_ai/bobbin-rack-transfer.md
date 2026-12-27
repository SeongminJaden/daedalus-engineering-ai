# Bobbin-rack target admission

The [paired evaluator](../../projects/manipulator/embodiment_bobbin_rack_transfer.py)
registers three axial inspection marks at 10 mm pitch in the arm base frame.
It uses the 3.59 and 3.61 mm plants' own achieved yaw releases, a frozen
policy, 150 g payload and a 64-tick clock. It chooses the first jointly
eligible mark before querying the policy.

The three marks lie 13.638, 9.000 and 10.050 mm from their nearest
historical goals. Each is inside the registered 20 mm exclusion distance.
All six design-specific geometric checks passed, but no mark was admitted.
No policy query or dynamic task ran. Both designs remain unassessed on this
fixture. The report retains the rejected registration and the two null
outcomes.

The next study should preregister a distinct fixture and its exclusion rule
before inspecting policy outcomes. Do not replace these marks in this
record or use them as held-out successes. Reused commissioning releases do
not test independent reset generalization.

[Execution report](embodiment-bobbin-rack-transfer-v1.json).
Reproduce with
`env -u PYTHONPATH OPENBLAS_NUM_THREADS=1 .venv/bin/python -m projects.manipulator.embodiment_bobbin_rack_transfer`.

[Flange-circle transfer](flange-circle-transfer.md) records two policy abstentions with no dynamic outcomes.
