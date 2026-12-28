import numpy as np
import pytest

from scripts import tag_turn_pivot_offset as study


def test_only_compensated_translations_change():
    source = study.tag.build()
    a, raw = study.tag.parse(source)
    b, other = study.tag.parse(study.shifted(source, .003))
    assert raw == other
    for name in ("tag17", "tag17-pivot"):
        for doc in (a, b):
            next(n for n in doc["nodes"] if n.get("name") == name).pop("translation")
    assert a == b


def test_channel_identity_can_hide_center_displacement():
    r = study.report()
    assert r["max_rotation_error_deg"] < 1e-10
    assert r["center_error_mm"][::2] == pytest.approx(
        6*np.sin(np.deg2rad([0, 0, 15, 30, 45])), abs=1e-6)
    assert r["projected_error_px"][0] < 1e-10
    assert r["projected_error_px"][-1] > 5
