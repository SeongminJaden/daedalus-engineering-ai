# Weigh-pan transfer from the commissioning release

The [registered contrast](embodiment-frame-pan-release-transfer-v1.json) keeps the selected short arm, 125 g payload, pan target and 32-tick horizon fixed. It replaces the achieved carton endpoint with the arm's archived commissioning release. The original release changes the tool position by 103.399 mm relative to the previous start.

The request passes the historical and training exclusion checks. Its displacement is 151.413 mm, beyond the frozen policy's 86.603 mm and adapted policy's 125 mm support radii. Both abstain. No new IK or dynamics run occurs, and direct-approach feasibility remains unknown. The [post-carton control](frame-weigh-pan.md) passed at 0.804 mm tracking error with a shared command.

This is a reused goal and archived release, not a fresh independently commissioned reset. A future study can collect a permitted demonstration for the new displacement and evaluate it on a separately registered reset.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_pan_release_transfer
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_pan_release_transfer.py
```
