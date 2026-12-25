import json
import numpy as np
import pytest
from projects.manipulator import embodiment_cube_datum_adapter as study


def test_exact_reproduction():
    result=study.audit()
    assert (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_train_only_seal_spacing_and_outside_control(monkeypatch):
    model,rows=study.fit()
    monkeypatch.setattr(study,"GOALS",([0.,0.,0.],[1.,1.,1.]))
    assert study.fit()==(model,rows)
    assert len(rows)==8 and model["training_sha256"]==study.source.digest(rows)
    original={"command_m":None}
    for row in rows:
        result=study.extend(original,model,row["tool_xyz"],row["goal_m"])
        assert np.subtract(result["command_m"],row["tool_xyz"])==pytest.approx(row["label_m"])
        with pytest.raises(ValueError,match="too near"):
            study.separation(rows,row["goal_m"])
        with pytest.raises(ValueError,match="too near"):
            study.separation(rows,[0,0,0],np.add(row["delta_m"],[.001,0,0]))
    assert study.extend(original,model,[0,0,0],[.019,0,0])["command_m"] is None
    issued={"command_m":[.1,0,0]}
    assert study.extend(issued,model,[0,0,0],[1,1,1]) is issued


def test_paired_release_and_no_resets():
    data=json.loads(study.ARCHIVE.read_bytes())
    assert data["model_sha256"]==study.source.digest(data["model"])
    for case in data["cases"].values():
        assert set(case["policies"])=={"frozen","adapted"}
        for policy in case["policies"].values():
            first, second=policy["legs"]
            assert study.source.digest(first["start"])==case["start_sha256"]
            if first["status"]=="passed":
                assert second["start"]=={k:first["outcome"]["run"]["trace"][-1][k] for k in study.rail.STATE}
            else:
                assert second["status"]=="blocked" and second["outcome"] is None
            for leg in (first,second):
                if leg["outcome"]:
                    assert min(leg["outcome"]["training_separation"].values())>=study.SPACING_M
                if leg["status"]=="abstained":
                    assert leg["outcome"]["run"] is None and leg["outcome"]["ik"] is None


def test_no_incremental_fresh_result_and_separate_reused_entry_commands():
    data=json.loads(study.ARCHIVE.read_bytes())
    for case in data["cases"].values():
        a,b = [case["policies"][m] for m in ("frozen","adapted")]
        assert a["eligible"] and b["eligible"]
        assert [l["outcome"]["execution_key"] for l in a["legs"]]==[l["outcome"]["execution_key"] for l in b["legs"]]
    for diagnostic in data["faceplate_diagnostic"].values():
        assert diagnostic["original"]["command_m"] is None
        assert diagnostic["adapted"]["branch"]=="cube_teacher_fit"
        assert diagnostic["run"] is None
