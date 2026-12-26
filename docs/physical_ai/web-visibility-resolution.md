# Camera crop resolution and target ownership

The [resolution study](../../scripts/study_workcell_visibility_resolution.py)
compares 48 × 32, 96 × 64 and 144 × 96 crop grids on two pins in two
views at 0.5 s. It uses a frozen-motion control and a synthetic projected
target shift of 1% of crop width. The latter changes image coordinates only.

For the shifted target, retained source ownership ranges from 98.07% to
98.53% at the coarsest grid and 98.63% to 99.00% at the finest grid.
The frozen control retains zero source target cells at all three grids.
The [recorded rows](web-workcell-visibility-resolution-v1.json) preserve
counts and coverage for each view, target and grid.

The finest grid is a comparison point. Cell-center sampling can change
the apparent retention of thin features. This experiment does not establish
continuous visibility, rendered detection or a WEB service result.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.study_workcell_visibility_resolution
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_visibility_resolution.py
```
