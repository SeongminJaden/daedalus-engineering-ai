import hashlib
import json
from pathlib import Path

import pytest

from projects.manipulator.embodiment_demo import demo_rows, load_demo
from projects.manipulator.embodiment_pilot import _digest


SOURCE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-demo-v1.json"


def test_static_pairing_and_file_identity():
    rows = list(demo_rows(SOURCE,"held_out"))
    assert len(rows)==len({r["row_id"] for r in rows})==12
    assert len({r["pair_id"] for r in rows})==4
    assert {r["source_sha256"] for r in rows}=={hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
    assert [sum(r["success"] for r in rows if r["forearm_change_m"]==d) for d in (-.02,0,.02)]==[2,3,3]
    with pytest.raises(ValueError,match="split"):
        list(demo_rows(SOURCE,"development"))


@pytest.mark.parametrize("case",["digest","time","frame","units","permission","provenance","nan"])
def test_reject_invalid_before_evaluation(tmp_path,case):
    doc = json.loads(SOURCE.read_bytes())
    if case=="digest":
        doc["demo_id"]="changed"
    elif case=="time":
        doc["samples"][-1]["t"]=0
    elif case=="frame":
        doc["frame"]="world"
    elif case=="units":
        doc["units"]["position"]="mm"
    elif case=="permission":
        doc["permitted_use"]=["redistribution"]
    elif case=="provenance":
        doc["provenance"]["kind"]="recorded"
    else:
        doc["samples"][-1]["xyz"][0]=float("nan")
    if case!="digest":
        doc.pop("content_sha256")
        doc["content_sha256"]=_digest(doc)
    path=tmp_path/"input.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        next(demo_rows(path))


def test_trajectory_group_survives_split_relabel(tmp_path):
    doc,_ = load_demo(SOURCE)
    doc.pop("content_sha256")
    doc["split"]="development"
    doc["content_sha256"]=_digest(doc)
    path=tmp_path/"copy.json"
    path.write_text(json.dumps(doc))
    assert next(demo_rows(path))["trajectory_group_id"]==next(demo_rows(SOURCE))["trajectory_group_id"]


def test_duplicate_split_cannot_hide_behind_valid_digest(tmp_path):
    path = tmp_path/"duplicate.json"
    path.write_text('{"split":"development",'+SOURCE.read_text().lstrip()[1:])
    with pytest.raises(ValueError,match="Duplicate"):
        load_demo(path,"held_out")
