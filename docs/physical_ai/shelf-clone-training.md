# Does historical training augmentation cover the shelf entry?

Twelve terrace and dogleg training transitions are combined with eight previously authored synthetic lessons from the short-arm sequential training study. The original versioned teacher supplies base-frame XYZ displacement labels. The added lessons’ full record digest, including all eight joint poses, must match the historical bundle. The generic point-displacement model uses the baseline ridge coefficient, a fresh 3×3 fit and the convex hull of the twenty training inputs. The design-specific policy weights from the historical bundle are unused. All seeds are fixed joint poses; there is no randomized sampling.

Only after freezing that model does the evaluator load the saved shelf entry. It verifies the baseline request, excludes exact shelf goals and the entry displacement from training, and compares both gates at exactly the same observed TCP. The shelf is reused evaluation evidence. The experiment was motivated by its prior abstention. No shelf data enter the fit or determine the eight lessons.

The baseline and augmented gates both abstained. Their largest signed facet-plane distances were +51.808 and +4.390 mm respectively. The requested Z displacement is −29.390 mm; the registered added lessons extend to −25 mm on Z. A training-domain control at half the first added displacement moved from +37.065 to −12.500 mm and received a command. This verifies a support expansion within the tested region. Neither policy issued a shelf command; no subsequent sites, tracking or physical execution were assessed.

```sh
.venv/bin/python -m projects.manipulator.embodiment_shelf_clone_training > /tmp/shelf-clone-training.json
cmp /tmp/shelf-clone-training.json docs/physical_ai/embodiment-shelf-clone-training-v1.json
.venv/bin/python -m pytest -q tests/test_embodiment_shelf_clone_training.py
```
