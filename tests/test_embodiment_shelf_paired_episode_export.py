import copy
import json
import pytest
from projects.manipulator import embodiment_shelf_paired_episode_export as export


def test_exact_regeneration_and_observed_roster():
    data=export.export()
    assert export.encode(data)+b"\n"==export.ARCHIVE.read_bytes()
    export.validate(json.loads(export.ARCHIVE.read_bytes()))
    episodes=data["episodes"]
    assert len({r["episode_id"] for r in episodes})==3
    assert {r["group_id"] for r in episodes}=={data["group_id"]}
    assert episodes[0]["protocol_sha256"]==episodes[1]["protocol_sha256"]!=episodes[2]["protocol_sha256"]
    assert episodes[0]["selected_seed"]!=episodes[1]["selected_seed"]==episodes[2]["selected_seed"]
    assert episodes[1]["design_sha256"]==episodes[2]["design_sha256"]!=episodes[0]["design_sha256"]
    assert [e["sites_status"] for e in episodes]==[["passed","failed"],["blocked","blocked"],["movement_failed","blocked"]]
    stages=[s for e in episodes for s in e["stages"]]
    assert len({s["execution_sha256"] for s in stages if s["labels"]})==9
    assert all(s["labels"] is None and s["action"] is None for s in stages if s["outcome"]=="blocked")
    actions=[s["action"] for s in stages if s["action"]]
    assert len(actions)==3
    assert all(a["decision"]["command_m"] is None and a["command_source"]=="deterministic_gain_one_teacher" for a in actions)


@pytest.mark.parametrize("change",["split","permission","blocked","duplicate","action"])
def test_refuses_leakage_fabricated_labels_and_duplicates(change):
    doc=copy.deepcopy(export.export())
    if change=="split": doc["split"]="train"
    elif change=="permission": doc["training_allowed"]=True
    elif change=="blocked": doc["episodes"][1]["stages"][2]["labels"]={"error_m":0.}
    elif change=="duplicate": doc["episodes"].append(doc["episodes"][0])
    else: doc["episodes"][0]["stages"][2]["action"]["command_source"]="frozen_policy"
    with pytest.raises(ValueError):
        export.validate(doc)


def test_refuses_tampered_source(tmp_path):
    import shutil
    sources=export.export()["source_files"]
    for name in sources:
        shutil.copyfile(export.ROOT/name,tmp_path/name)
    (tmp_path/"embodiment-shelf-teacher-hold-v1.json").write_text("{}")
    with pytest.raises(ValueError,match="Changed source"):
        export.export(tmp_path)
