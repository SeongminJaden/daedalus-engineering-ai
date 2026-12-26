import pytest

from scripts.choose_app_mip_quality import audit, choose, review


def test_registered_memory_quality_tradeoff():
    cases = audit()["cases"]
    assert [c["chosen_level"] for c in cases] == [2, None, None]
    assert all(not c["execution_authorized"] for c in cases)
    assert cases[1]["scores"][-1]["failures"] == ["rgb", "edge"]


def test_inclusive_limits_and_invalid_evidence():
    row = dict(first_level=0, modeled_scene_bytes=1024**2,
               mean_absolute_rgb_error=1, mean_signed_edge_error=2)
    assert choose([row], 1, 1, 2)["chosen_level"] == 0
    with pytest.raises(ValueError):
        choose([row,row], 1, 1, 2)
    with pytest.raises(ValueError):
        review(0, 1, 2)
