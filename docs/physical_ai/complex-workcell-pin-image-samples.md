# Sparse image-ray screen for the animated workcell

The [screen](../../scripts/audit_workcell_pin_image_samples.py) projects each
moving pin's bounding box into three fixed 1280 × 720 pinhole views. At 0.25
and 0.5 s it casts a 5 × 5 grid of rays through that box. A ray counts as
visible when it hits the target before any other opaque source triangle.
Target misses, occlusion and out-of-frame samples remain separate.

At 0.25 s the first pin has 21, 25 and 21 visible samples in the original,
elevated and reverse views respectively. The second has no visible samples
in any view. At 0.5 s both pins have 21, 25 and 21 visible samples. The
elevated view fills the sampled target box more completely in this test.
Different boxes imply different ray locations, so counts cannot be read as
pixel-area ratios across views.

The [record](complex-workcell-pin-image-samples-v1.json) uses synthetic source
geometry and fixed camera assumptions. It does not measure rendered coverage,
transparency, sensor noise, camera mounting or service output. No optimizer
job was submitted.

```sh
.venv/bin/python -m scripts.audit_workcell_pin_image_samples
.venv/bin/python -m pytest -q tests/test_audit_workcell_pin_image_samples.py
```
