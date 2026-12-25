import json
import numpy as np
import pytest
from projects.manipulator import embodiment_tooling_stop_adapter as study


def test_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_training_only_and_refusal():
    d=json.loads(study.ARCHIVE.read_bytes())
    original=json.loads(study.panel.cube.ARCHIVE.read_bytes())
    model,rows,volumes=study.fit(original)
    assert model==d["model"] and rows==d["training"] and len(rows)==16
    assert volumes["augmented_m3"]>volumes["original_m3"]
    assert all(r["goal_m"]!=d["request"]["goal_xyz"] for r in rows)
    # A held-out observation cannot change the fit via an unrelated report field.
    original["evaluation"]={"goal_m":[1,2,3]}
    assert study.fit(original)[0]==model
    original["train_rows"][0]["label_m"][0]+=.001
    with pytest.raises(ValueError):
        study.fit(original)


def test_extended_support_and_physical_evidence():
    d=json.loads(study.ARCHIVE.read_bytes())
    controls={"command_m":None}
    model=d["model"]
    assert study.panel.cube.extend(controls,model,[0,0,0],[1,1,1])["command_m"] is None
    new=study.panel.cube.extend(controls,model,[0,0,0],[.023,0,0])
    np.testing.assert_allclose(new["command_m"],[.023,0,0],atol=1e-12)
    assert study.panel.cube.extend(new,model,[0,0,0],[.023,0,0]) is new
    for m in d["modes"].values():
        k=m["execution_key"]
        if k is None:
            assert m["status"] in ("excluded","abstained")
        else:
            result=d["executions"][k]
            assert result["status"]==m["status"]
            if result["run"]:
                r=result["run"]
                assert study.source.digest(r["trace"])==r["trace_sha256"]
                assert all(r["checks"].values())==r["passed"]
