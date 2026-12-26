# Camera exposure error budgets

The [screen](../../scripts/screen_workcell_exposure_error.py) compares sampled
centroid error and absolute RMS spread error against separate pixel caps.
It requires the complete registered camera sample roster and preserves
unresolved samples. Both quantities must pass for a sample to qualify.

With illustrative caps of 0.5 px for centroid and 0.25 px for spread error,
the identical control passes all 24 samples. The frozen control exceeds at
least one cap at 18 samples and passes six. Its maximum centroid error is
18.486 px and maximum spread error is 0.356 px. These results use projected
source bounding-box centers and synthetic translations. They do not measure
rendered image quality, occlusion, physical sensors or a new WEB result.

```sh
.venv/bin/python -m scripts.screen_workcell_exposure_error COMPARISON.json --centroid-cap-px 0.5 --spread-error-cap-px 0.25
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m pytest -q tests/test_workcell_exposure_error_screen.py
```
