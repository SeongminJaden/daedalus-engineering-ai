# Frozen Cartesian regression benchmark

The [benchmark](embodiment-frozen-cartesian-regression-v1.json) fits Gaussian kernel ridge regression to 32 existing synthetic teacher-labelled Cartesian translations. Kernel width is the median pairwise training distance and ridge regularization is fixed at 10⁻⁶. The model digest covers the training sources, centers, weights and support radius before evaluation inputs are opened. The radial control has the same maximum training radius. The hull uses its narrower support.

On 18 archived cap-curriculum teacher requests withheld from this fit, mean regression command error is 0.519 mm and maximum error is 0.686 mm. On the weigh-pan and drain-collar geometric references, errors are 0.260 mm and 2.730 mm respectively. Regression and radial issue all 20 requests. Radial matches the gain-aligned references to numerical precision. The hull abstains on drain-collar.

These evaluation groups were studied previously and are not a fresh test set. The last two references are desired displacements rather than physical demonstrations. No motion, task success, hardware or policy fine-tuning is measured. A genuinely independent task and a nontrivial teacher are needed to test whether learning adds value.

```sh
OPENBLAS_NUM_THREADS=1 python -m projects.manipulator.embodiment_frozen_cartesian_regression
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_embodiment_frozen_cartesian_regression.py
```
