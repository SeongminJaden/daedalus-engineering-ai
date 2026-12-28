import numpy as np

from scripts import tag_turn_border as study


def test_partition_and_prior_payload_order():
    uv, groups = study.regions()
    assert np.all(np.sum(list(groups.values()),axis=0)==1)
    assert [mask.sum() for mask in groups.values()] == [36,28,36]
    np.testing.assert_array_equal(uv[:,groups["payload"]], (np.indices((6,6))[::-1].reshape(2,-1)+2.5)/10)


def test_clear_payload_does_not_imply_clear_border():
    data = study.report()
    for name in ("minus_x","plus_x"):
        row = data["views"][name]
        assert row["payload"] == [36]*9
        assert min(row["border"]) == 25
        assert max(row["margin"]) < 36
    for region, size in data["region_sizes"].items():
        assert data["views"]["union"][region] == [size]*9
