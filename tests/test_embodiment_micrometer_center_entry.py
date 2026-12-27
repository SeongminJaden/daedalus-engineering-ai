import pytest
from projects.manipulator import embodiment_micrometer_center_entry as study


def test_center_is_blocked_after_commissioning():
    d=study.report()
    assert d["center_prefix"]["lattice_records"]==d["center_prefix"]["high_records"]==0
    assert d["center_suffix"]["physical_passed"] is None
    assert d["discrete_decisions"]["with_center"]["status"]=="unknown"
    assert all(r["prefix"]["status"]=="verified_high_handoff" for r in d["endpoint_controls"].values())


def test_wrong_commissioned_start_rejected_before_using_endpoint():
    entry,high=[study.fmt.read(study.fmt.ROOT,*s) for s in (study.ENTRY,study.HIGH)]
    actual=entry["rows"][0]["start"]
    with pytest.raises(ValueError,match="Wrong commissioned release"):
        study.inspect(actual["identity"],entry,high,dict(actual,release_sha256="other"))
