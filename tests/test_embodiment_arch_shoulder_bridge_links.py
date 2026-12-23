import json
from collections import Counter

import pytest
from projects.manipulator import embodiment_arch_shoulder_bridge_links as model


def test_archive_reproduces_exactly():
    archive = model.prior.fixed.bc.ROOT / "embodiment-arch-shoulder-bridge-links-v1.json"
    assert archive.read_bytes() == (json.dumps(model.study(), indent=2, allow_nan=False) + "\n").encode()


def test_intended_contact_and_unintended_upper_arm_interference():
    archive = model.prior.fixed.bc.ROOT / "embodiment-arch-shoulder-bridge-links-v1.json"
    data = json.loads(archive.read_bytes())
    assert len(data["rows"]) == 96
    for h, overlaps in zip(model.prior.readiness.HEIGHTS_MM, (32, 32, 26), strict=True):
        rows = [r for r in data["rows"] if r["height_mm"] == h]
        assert len({(r["pair_id"],r["mode"],r["site"]) for r in rows}) == 32
        assert Counter(r["links"]["upper_arm"]["status"] for r in rows) == Counter(
            positive_material_overlap=overlaps, positive_gap=32-overlaps)
        for r in rows:
            assert len(r["links"]) == 6
            assert r["links"]["base_column"] == dict(status="touch_or_unresolved", distance_mm=0,
                                                      common_volume_mm3=0)
            assert all(m["distance_mm"] > 0 for n, m in r["links"].items()
                       if n not in ("base_column", "upper_arm"))
    assert max(r["links"]["upper_arm"]["common_volume_mm3"] for r in data["rows"]) == pytest.approx(930.61378192)
