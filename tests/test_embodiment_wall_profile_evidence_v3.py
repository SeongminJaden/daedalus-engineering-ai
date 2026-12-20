from copy import deepcopy
import json
import pytest

from projects.manipulator import embodiment_wall_profile_evidence_v3 as s


def inputs():
    ref=s.v1.ref
    parent=ref.frozen(s.BATCH.parent_file,s.BATCH.parent_sha)
    primary=ref.frozen(s.PRIMARY_FILE,s.PRIMARY_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",parent["sources"]["embodiment-wall-lower-endpoint-v1.json"])
    return parent,primary,control


def test_midpoint_preserves_relative_bias(monkeypatch):
    monkeypatch.setattr(s.midpoint.upper.transfer.bias.prior.pilot,"simulate",lambda n,**kw:kw)
    for name,phase in s.midpoint.upper.CELLS:
        kw=s.midpoint.upper.replay((name,phase),fractions=[1.],wall_mm=5.96)
        assert kw["wall_mm"]==5.96 and kw["task_id"]=="panel_rows-02" and kw["velocity_phase"]==phase
        assert kw.get("indicated_mm",5.96)==(5.94 if name=="torque_only" else 5.96)


def test_v3_is_two_verified_additions_to_v2():
    parent,primary,control=inputs()
    frozen=deepcopy(parent)
    result=s.BATCH.extend(parent,primary,control)
    assert parent==frozen and result==json.loads((s.v1.ref.ROOT/"embodiment-wall-profile-evidence-v3.json").read_bytes())
    changed=[b for a,b in zip(parent["records"],result["records"],strict=True) if a!=b]
    assert {(r["station"],r["wall_mm"],r["assignment"],r["velocity_phase"]) for r in changed}=={
        ("panel_rows-02",5.96,"matched",0.),("panel_rows-02",5.96,"torque_only",.5)}
    assert result["counts"]["unknown"]==8 and result["parent_sha256"]==s.BATCH.parent_sha
    for case in primary["cases"]:
        row=s.v1.query(result,"panel_rows-02",5.96,case["assignment"],case["velocity_phase"])
        assert row["metrics"]==s.v1.midpoint.metrics(case["trial"])
        assert row["source_sha256"]==s.PRIMARY_SHA


def test_wrong_parent_or_incomplete_batch_rejected():
    parent,primary,control=inputs()
    primary["cases"].pop()
    with pytest.raises(ValueError,match="coordinates"):
        s.BATCH.extend(parent,primary,control)
    primary["source_sha256"][s.BATCH.parent_file]="unverified"
    with pytest.raises(ValueError,match="Incompatible"):
        s.BATCH.extend(parent,primary,control)
