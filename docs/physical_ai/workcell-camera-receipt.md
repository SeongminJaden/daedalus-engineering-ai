# Workcell camera review bound to a manual receipt

The [review](../../scripts/review_workcell_camera_receipt.py) binds a supplied
GLB to its source and declared run receipt before comparing two pin targets
in two fixed source-camera crops at 0.5 s. The 96 × 64 cell-center raster
records retained, lost and gained ownership and paired depth error. A missing
or unsupported target remains unresolved.

The [synthetic controls](workcell-camera-receipt-controls-v1.json) retain all
4,102 source cells per target in the original view and 4,560 in the elevated
view for the identity. The frozen-motion control retains zero in all four
crops. These are local controls and have no service provenance.

WEB receipts must declare the matching source, output, settings and run.
APP review additionally requires matching declared closed-cloud evidence
and a reviewed plan. The checks do not authenticate the service or authorize
spending. Raster samples do not establish rendered detection or continuous
visibility.

```sh
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_camera_receipt
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_camera_receipt PRIVATE_RECEIPT.json RETURN.glb
OPENBLAS_NUM_THREADS=1 .venv/bin/python -m scripts.review_workcell_camera_receipt PRIVATE_RECEIPT.json RETURN.glb --bundle PRIVATE_BUNDLE.json --cloud PRIVATE_CLOUD.json --plan-as-of ISO_TIMESTAMP_WITH_TIMEZONE
```

Use `--time` to select a clip instant. The [timing control](workcell-camera-timing.md) shows how a shared plateau can hide a delayed pin.
