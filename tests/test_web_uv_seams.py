import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from scripts import audit_web_uv_seams as seams


def test_repeat_u_and_clamp_v():
    img = Image.fromarray(np.array([[[0, 0, 0], [200, 100, 50]],
                                    [[40, 20, 10], [240, 120, 60]]], dtype=np.uint8))
    np.testing.assert_allclose(seams.sample(img, [[.25, -1], [1.25, -1]]), [[0, 0, 0]]*2)
    np.testing.assert_allclose(seams.sample(img, [[.75, 2]]), [[240, 120, 60]])
    with pytest.raises(ValueError):
        seams.sample(img, [[float("nan"), 0]])


def test_archived_seam_control():
    report = seams.audit()
    archived = json.loads(Path("docs/physical_ai/web-uv-seam-control-v1.json").read_text())
    assert report == archived
    assert all(r["max_rgb_error"] == 0 for r in report["identity"])
    assert sum(r["seam_triangles"] for r in report["wrapped"]) > 0
    assert max(r["max_seam_rgb_error"] or 0 for r in report["wrapped"]) > 0
