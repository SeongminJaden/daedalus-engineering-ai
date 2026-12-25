# Prospective bracket positioning check of the bayonet wall choice

The synthetic bracket inspection task uses a single authored base-frame TCP datum at (449, 176, 41) mm with a 0.5 s deadline. The task specification and winner of the prior nominal-contact requirement are hashed together before either policy request. This family was authored for evaluation; it has no sensor, image or physical bracket measurements. The target, deadline and limits were fixed before inference.

Both short AK10 arms use their own verified commissioning release, the same 125 g payload, frozen Cartesian policy cascade and registered IK and 32/256 Hz rigid plant. The request is screened against the archived training/development exclusions plus the bayonet, collar, gasket and focus task sources; the cube adapter's training points also have a 4 mm minimum goal and displacement separation. A rejected query or failed IK leaves the simulated run absent. Both walls are evaluated; the comparator cannot replace the sealed selection. Completion requires 1 mm tracking, no torque clipping at ±3.50 N·m, and sampled stock and beam checks.

This is one prospective free-space positioning datum with reused trained models and commissioning states. It does not establish cross-family contact-force performance or isolate the effects of wall thickness from the commissioning protocol.

Generate with `.venv/bin/python -m projects.manipulator.embodiment_bracket_datum_transfer`. Verify with `.venv/bin/python -m pytest -q tests/test_embodiment_bracket_datum_transfer.py`.

Both arms issued the same command through the sealed axis-augmented linear adapter. Neither request duplicated any of the 160 goals or 232 displacements in the registered exclusion bank. The selected 4 mm arm reached 0.412751 mm terminal error and 84.0295 kPa peak modeled stress, but clipped 7/16 commands at a 3.548144 N·m peak request. The 3.5 mm comparator reached 0.357395 mm error, 92.2039 kPa stress and a 3.422061 N·m peak with zero clips. Both passed the sampled stock and displacement gates. The sealed 4 mm choice therefore failed this positioning task; the comparator passed.
