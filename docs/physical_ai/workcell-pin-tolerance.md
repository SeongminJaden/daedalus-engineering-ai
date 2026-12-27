# Workcell pin fit under declared radial uncertainty

The [local screen](../../scripts/screen_workcell_pin_tolerance.py) subtracts nonnegative bounds for pin radius growth, inward bore displacement and center error from the fixed-axis mid-plane clearance. The center bound is an arbitrary radial displacement. The lower bound is conservative for the stated model. A nonpositive bound means positive clearance is not guaranteed, with no claim of actual interference.

The [synthetic control](workcell-pin-tolerance-controls-v1.json) assumes 1 µm for each bound. It compares the pinned 002 source with a synthetic 5 µm bushing shift. At the sampled 18 µm center offset, none of 288 source heading samples retain a positive lower bound. Three candidate samples do. The shift changes the sampled results without establishing a service defect. The control uses a 19.96 mm nominal pin and 36 bushings.

The WEB mode requires a matching completed declared receipt. Full-depth insertion, tilt, compliance and measured manufacturing tolerances remain unassessed. No WEB return was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_pin_tolerance --control
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_pin_tolerance --web RECEIPT.json RETURN.glb --bounds-um 1 1 1
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_workcell_pin_tolerance.py
```
