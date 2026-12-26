import numpy as np
import pytest

from scripts import audit_3dgs_editor_return as audit
from scripts import screen_3dgs_edit_projection as screen


def test_projection_controls_distinguish_edit_and_visual_damage():
    result = screen.controls()
    for rows in result["views"].values():
        assert rows["expected"]["mean_absolute_rgb_error"] == 0
        for name in ("unchanged", "wrong_region", "reduced_opacity"):
            assert rows[name]["mean_absolute_rgb_error"] > 1e-5
        assert rows["reduced_opacity"]["mean_absolute_alpha_error"] > 1e-3


def test_projection_is_deterministic_and_view_dependent():
    blob = audit.deletion_control("guard")
    a, _ = screen.project(blob, screen.VIEWS["front"])
    b, _ = screen.project(blob, screen.VIEWS["front"])
    c, _ = screen.project(blob, screen.VIEWS["oblique"])
    assert np.array_equal(a, b)
    assert not np.allclose(a, c)
