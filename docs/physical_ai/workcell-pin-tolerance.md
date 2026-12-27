# Workcell pin fit under declared radial uncertainty

The [local screen](../../scripts/screen_workcell_pin_tolerance.py) subtracts nonnegative bounds for pin radius growth, inward bore displacement and center error from the fixed-axis mid-plane clearance. The center bound is an arbitrary radial displacement. The lower bound is conservative for the stated model. A nonpositive bound means positive clearance is not guaranteed, with no claim of actual interference.

The [synthetic control](workcell-pin-tolerance-controls-v1.json) assumes 1 µm for each bound. It compares the pinned 002 source with a synthetic 5 µm bushing shift. At the sampled 18 µm center offset, none of 288 source heading samples retain a positive lower bound. Three candidate samples do. The shift changes the sampled results without establishing a service defect. The control uses a 19.96 mm nominal pin and 36 bushings.

The WEB mode requires a matching completed declared receipt. Full-depth insertion, tilt, compliance and measured manufacturing tolerances remain unassessed. No WEB return was evaluated.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_pin_tolerance --control
OPENBLAS_NUM_THREADS=1 python -m scripts.screen_workcell_pin_tolerance --web RECEIPT.json RETURN.glb --bounds-um 1 1 1
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_screen_workcell_pin_tolerance.py
```

## Bound review and local drafts

The [WEB draft helper](../../scripts/draft_workcell_pin_tolerance.py) requires a matching completed receipt and selects one witness where the source retains positive margin and the return does not under the same declared bounds. The draft labels the bounds as assumptions and requires manual verification. No service finding is established.

The [APP reviewer](../../scripts/review_app_pin_tolerance.py) requires both declared closed cloud sessions before screening the 002 return. It checks the source and output identities again. Neither helper submits a report or authorizes spending.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.draft_workcell_pin_tolerance RECEIPT.json RETURN.glb --bounds-um 1 1 1
OPENBLAS_NUM_THREADS=1 python -m scripts.review_app_pin_tolerance BUNDLE.json RECEIPTS.json CLOUD_FILES.json OUTPUTS.json SETTINGS.json --build BUILD --plan-as-of 2026-12-27T00:00:00Z --bounds-um 1 1 1
```

The APP reviewer also prepares a [local draft](../../scripts/review_app_pin_tolerance.py) with `--draft` after declared receipt binding and a lost-margin witness. The draft does not establish a service defect.

## Local integration controls

The [integration tests](../../tests/test_pin_tolerance_bound_integration.py) exercise the real fixed-axis GLB comparison with synthetic declared WEB and APP receipts. A shifted control produces a local draft under 0.5, 0.25 and 0.25 µm bounds. The identity control produces no WEB draft, and changed cloud receipt bytes block APP review. The APP control runs the complete paired review before the tolerance draft. No service result or submission is established.

```sh
OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_pin_tolerance_bound_integration.py
```
