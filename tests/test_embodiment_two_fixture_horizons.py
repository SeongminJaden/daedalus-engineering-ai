from copy import deepcopy
import hashlib
import pytest

from projects.manipulator import embodiment_two_fixture_horizons as study


def test_reproducible_dual_fixture_choices():
    d=study.audit()
    assert hashlib.sha256(study.dataset.prior.encoded(d).encode()).hexdigest()=="1f118277b828da9325ffb3d6087a60da93c1e700ee9810f8730bd3f22c48dbae"
    prefix=d["scenarios"]["prefix"]
    assert prefix["registered"]["choice"]=="4.1"
    assert prefix["registered"]["candidates"]["4.0"]["failed_tasks"]==["manifold"]
    assert prefix["illustrative_97kpa"]["eligible"]==["4.0","4.1"]
    assert prefix["illustrative_97kpa"]["choice"]=="4.0"
    for result in d["scenarios"]["full"].values():
        assert result["choice"] is None
        for c in result["candidates"].values():
            assert c["incomplete_tasks"]==["reed_switch"]
            assert c["by_task"]["reed_switch"]["complete_elapsed_s"] is None


def inputs():
    ds=study.dataset.pinned(study.dataset.ROOT/"embodiment-equivariant-wall-dataset-v1.json",study.dataset.EXPORT_SHA)
    rec={w:study.dataset.pinned(study.dataset.ROOT/name,sha) for w,(name,sha) in study.reed.PINS.items()}
    return ds["selection_inputs"],rec


def test_no_eligible_choice_from_partial_family_coverage():
    packet,records=inputs()
    episodes=study.bind(packet,records)
    del episodes["reed_switch"]["4.1"]
    c=study.decide(episodes,1,dict(mass_kg=1.33,deadline_s=3.,requested_nm=4.,stress_pa=95000.))
    assert c["choice"] is None and c["candidates"]["4.1"]["status"]=="unknown"


def test_same_design_and_shared_commissioning_required():
    packet,records=inputs()
    bad=deepcopy(records)
    bad["4.1"]["phases"]["movement"]["metrics"]["stress_pa"]=0
    with pytest.raises(ValueError,match="commissioning"):
        study.bind(packet,bad)
    bad=deepcopy(records)
    bad["4.0"]["receipt"]["body"]["design_sha256"]="0"*64
    bad["4.0"]["receipt"]["sha256"]=study.dataset.prior.digest(bad["4.0"]["receipt"]["body"])
    with pytest.raises(ValueError,match="mismatch"):
        study.bind(packet,bad)
