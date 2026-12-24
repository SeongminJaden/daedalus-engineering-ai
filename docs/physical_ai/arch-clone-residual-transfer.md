# Training-only Cartesian residual transfer to the registered arch family

Freeze the original displacement checkpoint. Use only its twelve teacher-labeled terrace and dogleg transitions, under their synthetic-training permission. Rotate inputs and labels together using all 24 proper cube rotations. The Cartesian gain-one teacher is rotation equivariant. Give each rotated pair weight 1/24, then fit a 3×3 residual to the frozen weights by weighted ridge regression with the original 10⁻⁶ m² coefficient and no intercept. Rebuild training support as the convex hull of the rotated inputs. This experiment combines model correction and support enlargement. Its fit uses no shelf examples, extra training-box lessons or arch requests.

Freeze the result before reading the pinned behavior-clone evaluation. Use both registered held-out arch origins as one task family, deduplicating repeated arm records. At each of three transitions per origin, supply the authored preceding Cartesian point as the observation and the next point as the goal. Both models see identical requests. Require family and task separation from training and check for exact augmented-displacement duplicates within 1 picometre. The historical task generator shares absolute origins across splits; these six requests represent three distinct displacement vectors, not six independent tasks.

Original support admitted one of three transitions per origin; the adapted hull admitted all three. On the two paired issued requests, command error decreased from 15.772 µm to 0.02362 µm. Across all six adapted requests the largest error was 0.03308 µm. An abstained request has no baseline error. These deterministic numbers compare Cartesian predictions against a synthetic ideal teacher on a reused registered family, distinct from shelf. They do not measure FK, tracking, interaction with a plant or physical performance.

```sh
.venv/bin/python -m projects.manipulator.embodiment_arch_clone_residual_transfer > /tmp/arch-residual.json
cmp /tmp/arch-residual.json docs/physical_ai/embodiment-arch-clone-residual-transfer-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_arch_clone_residual_transfer.py
```
