# Camera sampling at a transition and a shared plateau

The [timing control](../../scripts/study_workcell_camera_timing.py) delays
only the second workcell pin's translation keys. The [local report](workcell-camera-timing-v1.json)
compares fixed source crops at 0.5 and 0.75 s in two views.

At 0.5 s the delayed pin loses all 4,102 original-view and 4,560 elevated-view
source cells. At 0.75 s both tracks share the same pin plateau, so the
delayed pin retains all sampled source cells with zero paired depth error.
The original-view first pin has no source cells at the latter instant and
remains unresolved.

The [receipt review](workcell-camera-receipt.md) accepts a clip time for
targeted WEB or declared closed APP comparisons. A single plateau frame
cannot establish timing fidelity. These controls do not establish continuous
visibility, rendered detection or service behavior.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_camera_timing
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_camera_receipt PRIVATE_RECEIPT.json RETURN.glb --time 0.75
```
