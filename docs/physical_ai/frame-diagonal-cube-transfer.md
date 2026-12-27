# Synthetic diagonal curriculum and label-roll arbor

The [paired study](embodiment-frame-diagonal-cube-transfer-v1.json) extends the signed-axis training set with eight center-to-corner labels on a synthetic 200 mm calibration cube. Labels use the existing synthetic teacher. The fitted checkpoint and training data are hashed before the target is scored.

The authored label-roll arbor standoff is 164.723 mm from the archived short-arm commissioning release. The historical goal gap is 45.826 mm and the nearest training-displacement gap is 11.215 mm. The original signed-axis policies abstain. The cube-trained hull and radial variants issue the same command. One shared IK endpoint passes the seven static checks, with 2.865 N·m holding torque, 60.401 kPa modeled beam stress and 23.534 mm minimum stock gap.

This is an exploratory synthetic target with a reused release and teacher. It does not establish dynamic tracking, contact, hardware performance or generalization across independent task families. The [earlier midpoint](frame-pan-midpoint.md) remains excluded and its successor blocked.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frame_diagonal_cube_transfer
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frame_diagonal_cube_transfer.py
```
