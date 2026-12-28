import pytest

from projects.manipulator import embodiment_annular_arbor_choice as study


def test_separate_task_caps_change_arm_and_reference():
    d = study.report()
    assert [v["selected"] for v in d["decisions"].values()] == [
        "125.462_mm/endpoint", "125.462_mm/segmented", "145.462_mm/segmented", None]
    assert d["evidence"]["plans"]["annular"]["policy_sha256"] != d["evidence"]["plans"]["arbor"]["policy_sha256"]
    blocked = d["decisions"]["precise_pair_torque_reserve"]["outcomes"]
    assert blocked["145.462_mm/segmented"]["annular"]["margins"]["torque_nm"] < 0
    assert blocked["125.462_mm/segmented"]["arbor"]["margins"]["endpoint_m"] < 0


def test_censored_arbor_cannot_borrow_other_arm():
    data = study.evidence()
    del data["arbor"]["145.462_mm"]
    chosen = study.select(data, arc_m=.0005, arbor_endpoint_m=.00035)
    assert chosen["selected"] is None
    assert chosen["outcomes"]["145.462_mm/segmented"]["joint"] == "unknown"
    assert chosen["outcomes"]["125.462_mm/segmented"]["joint"] == "failed"


@pytest.mark.parametrize("field", ["arm_sha256", "start"])
def test_cannot_pair_different_design_or_commissioning(monkeypatch, field):
    read = study.io.read
    def swapped(root, name, sha):
        doc = read(root, name, sha)
        if name == study.ARBOR[0]:
            original, shorter = (doc["cases"][k] for k in ("original", "shorter"))
            if field == "start":
                shorter["start"] = original["start"]
            else:
                shorter["design"][field] = original["design"][field]
        return doc
    monkeypatch.setattr(study.io, "read", swapped)
    with pytest.raises(ValueError, match="plant or commissioning"):
        study.evidence()


@pytest.mark.parametrize("invalid", [None, float("nan"), -1., "missing"])
def test_invalid_arbor_metrics_cannot_qualify(invalid):
    data = study.evidence()
    data["arbor"]["125.462_mm"]["endpoint_m"] = invalid
    decision = study.select(data)
    assert decision["outcomes"]["125.462_mm/endpoint"]["joint"] == "unknown"
    assert decision["selected"] == "145.462_mm/endpoint"
