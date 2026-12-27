import copy
import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_lattice_datum_execution as study


@pytest.fixture(scope="module")
def report():
    path=os.getenv("LATTICE_DATUM_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_seal_recommendation_and_refuse_substitute():
    admission,adapter=map(study.io.pinned,(study.CONTROL,study.lattice.ADAPTER))
    starts,hist,train,_=study.lattice.geometry_inputs()
    _,_,_,_,policy,_,_=study.relay.socket.previous.registry()
    seal=study.seal(admission,starts,hist,train,policy,adapter["model"])
    assert seal["body"]["selected_goal_m"]==[.475,.220,.020]
    assert len(seal["body"]["candidates"])==1 and seal["body"]["candidates"][0]["eligible"]
    altered=copy.deepcopy(admission)
    altered["screening"]["recommended_xyz_mm"]=[450,220,20]
    with pytest.raises(ValueError,match="target"):
        study.seal(altered,starts,hist,train,policy,adapter["model"])


def test_distinct_commands_and_physical_witnesses(report):
    seal=report["registration"]
    assert study.io.digest(seal["body"])==seal["sha256"]
    assert (seal["body"]["ticks"],seal["body"]["payload_kg"],seal["body"]["rates_hz"])==(64,.15,[32,256])
    count=0
    for row,ref in zip(report["rows"],(study.lattice.grid.lower.YAW,study.lattice.grid.YAW),strict=True):
        ctrl=study.io.pinned(ref)
        state=study.relay.cap.verify_release(ctrl)
        assert row["start"]==dict(identity=ctrl["identity"],release_sha256=study.io.digest(state))
        keys=set()
        for result in row["policies"].values():
            command=result["action"]["command_m"]
            if command is None:
                assert result["execution"] is None and result["physical_passed"] is None
                continue
            key=study.io.digest(dict(start=row["start"],protocol_sha256=seal["sha256"],command_m=command))
            keys.add(key)
            assert result["execution"]==key
            w=row["executions"][key]
            assert w["assessment"]["passed"]==result["physical_passed"]
            if w["run"] is not None:
                run=w["run"]
                assert run["ticks"]==64 and study.io.digest(run["trace"])==w["assessment"]["trace_sha256"]
                assert all(run["trace"][0][k]==v for k,v in state.items())
                assert run["peak_requested_nm"]==w["assessment"]["metrics"]["requested_nm"]
        assert set(row["executions"])==keys
        count+=sum(w["run"] is not None for w in row["executions"].values())
    assert count==report["unique_plant_runs"]<=2
