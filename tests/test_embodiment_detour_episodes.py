import json
import shutil
import pytest
from projects.manipulator import embodiment_detour_episodes as study


def test_exact_package_and_group():
    study.validate(study.ROOT,study.ROOT)
    data,manifest=study.render()
    rows=[json.loads(line) for line in data.splitlines()]
    m=json.loads(manifest)
    assert len(rows)==len(set(r["episode_id"] for r in rows))==3
    assert {r["group_id"] for r in rows}=={m["groups"][0]["group_id"]}
    assert {r["split"] for r in rows}=={"reused_synthetic_evaluation"}
    assert [r["payload_kg"] for r in rows]==[0,.125,.125]
    assert [r["eligible"] for r in rows]==[True,False,False]
    for r in rows:
        original=json.loads((study.ROOT/r["source_file"]).read_bytes())
        for phase,source in zip(r["phases"],original["stages"],strict=True):
            assert phase["trace_sha256"]==study.sha(study.encode(source["run"]["trace"]))
            assert phase["peak_stress_pa"]==source["metrics"]["peaks"]["stress_pa"]["stress_pa"]
            assert phase["clipped_commands"]==source["run"]["clipped_commands"]
    assert [r["phases"][0]["clipped_commands"] for r in rows]==[0,14,9]
    assert [len(r["phases"][0]["stock_failures"]) for r in rows]==[0,1,3]


def test_tampered_source_and_semantic_mismatch(tmp_path):
    for k in study.PINS:
        shutil.copyfile(study.ROOT/study.filename(k),tmp_path/study.filename(k))
    src=study.inputs(tmp_path)
    src[study.EPISODES[2]]["reference_sha256"]=src[study.EPISODES[0]]["reference_sha256"]
    with pytest.raises(ValueError,match="Unpaired"):
        study.build(src)
    with (tmp_path/study.filename(study.EPISODES[2])).open("ab") as file:
        file.write(b" ")
    with pytest.raises(ValueError,match="Source SHA mismatch"):
        study.render(tmp_path)


def test_relabel_and_duplicate_refused(tmp_path):
    data,manifest=study.render()
    rows=[json.loads(line) for line in data.splitlines()]
    dest=tmp_path/(study.STEM+".jsonl")
    (tmp_path/(study.STEM+"-manifest.json")).write_bytes(manifest)
    for modified in ([dict(rows[0],split="training"),*rows[1:]],[rows[0],*rows]):
        dest.write_bytes(b"".join(study.encode(r)+b"\n" for r in modified))
        with pytest.raises(ValueError,match="group assignment"):
            study.validate(study.ROOT,tmp_path)
