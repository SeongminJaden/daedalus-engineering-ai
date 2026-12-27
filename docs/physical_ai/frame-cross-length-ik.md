# Reciprocal IK transfer between forearm lengths

The [experiment](../../projects/manipulator/embodiment_frame_cross_length_ik.py) copies geometric joint references between the short and nominal arms at three archived Cartesian commands. It then applies recipient-model position IK with budgets of zero, one and 70 iterations. Each endpoint is checked against the same loaded static limits. The source references include nominal geometric paths that failed a static gate.

Copied references miss the commands by 19.996–20.003 mm. One update reduces error to 1.086–1.145 mm, still above the 0.100 mm tolerance. All six converged endpoints are within 0.002 mm. The short arm passes all three loaded endpoint checks. The nominal arm exceeds the 1.20 kg cap by 9.052 g and remains ineligible. Two copied nominal postures also exceed the stress cap.

This is a retrospective geometric comparison on two dowel marks and one ceramic mark. It does not evaluate a learned morphology adapter, recipient policy queries, continuous paths, dynamics or hardware.

The [versioned report](embodiment-frame-cross-length-ik-v1.json) retains the copied and retargeted states, gates and source lineage.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_cross_length_ik
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_cross_length_ik.py
```
