import pytest

from scripts.screen_app_mip_residency import audit, levels, review


def test_mip_chain_and_full_model():
    assert [x["rgba8_bytes"] for x in levels(4, 2)] == [32, 8, 4]
    rows = audit()["rows"]
    assert rows[0]["modeled_texture_savings_bytes"] == 0
    assert all(a["modeled_texture_bytes"] > b["modeled_texture_bytes"] for a,b in zip(rows,rows[1:]))
    assert len({r["geometry_bytes"] for r in rows}) == 1
    assert all(not r["execution_authorized"] for r in rows)


def test_invalid_source_and_level():
    with pytest.raises(ValueError):
        review("0"*64, 0)
    with pytest.raises(ValueError):
        review(audit()["rows"][0]["source_sha256"], 100)
    with pytest.raises(ValueError):
        levels(0, 1)
