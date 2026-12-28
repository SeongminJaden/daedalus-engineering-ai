import pytest
from projects.manipulator import embodiment_annular_direction_pair as study


def test_pair_preserves_common_release_and_changed_reference():
    d=study.report()
    assert len(d["aligned_movements"])==9 and all(not r["same_reference"] for r in d["aligned_movements"])
    assert d["aligned_movements"][4]["same_end_reference"]
    assert not d["aligned_movements"][4]["same_start_reference"]
    for ep in d["directions"].values():
        assert ep["commands"]==192
        assert [r["commands"] for r in ep["movements"]]==[16]*4+[64]+[16]*4


@pytest.mark.parametrize("change",["reference","command","rms"])
def test_invalid_archive_comparison_rejected(change):
    c=study.w.io.read(study.w.io.ROOT,*study.outward.first.CALIBRATION)["result"]
    phases=c["phases"]
    runs=[r["run"] for r in phases["first_index"]["segments"]]+[phases["return"]["run"]]+[
        r["run"] for r in phases["second_index"]["segments"]]
    if change=="reference":
        runs[-1]["source_reference_sha256"]=runs[0]["source_reference_sha256"]
    if change=="command":
        runs[3]["trace"][2]["command"]=None
        runs[3]["trace_sha256"]=study.w.io.digest(runs[3]["trace"])
    if change=="rms":
        c["six_second_rms_nm"][1]+=.01
    with pytest.raises(ValueError):
        study.audit(runs,phases["first_index"]["start"],c["six_second_rms_nm"],c["terminal"])


def test_same_split_as_reused_calibration_episode():
    pair = study.report()
    panel = study.w.io.read(study.w.io.ROOT, *study.selection.SOURCE)
    assert pair["split"] == panel["split"]
    assert pair["evaluation_group"] == panel["evaluation_group"]
    prior = panel["episodes"][pair["reused_negative_episode"]]
    assert prior["trace_sha256"] == [r["trace_sha256"] for r in pair["directions"]["negative"]["movements"]]
