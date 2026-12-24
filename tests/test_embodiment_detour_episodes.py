import json
import shutil
import pytest
from projects.manipulator import embodiment_detour_episodes as study


def test_exact_package_and_group():
    study.validate(study.ROOT,study.ROOT)
    data,manifest=study.render()
    rows=[json.loads(line) for line in data.splitlines()]
    m=json.loads(manifest)
    assert len(rows)==len(set(r["episode_id"] for r in rows))==4
    assert {r["group_id"] for r in rows}=={m["groups"][0]["group_id"]}
    assert {r["split"] for r in rows}=={"reused_synthetic_evaluation"}
    assert [r["payload_kg"] for r in rows]==[0,.125,.125,.125]
    assert [r["eligible"] for r in rows]==[True,False,False,False]
    for r in rows:
        original=json.loads((study.ROOT/r["source_file"]).read_bytes())
        for phase,source in zip(r["phases"],original["stages"],strict=True):
            assert phase["trace_sha256"]==study.sha(study.encode(source["run"]["trace"]))
            assert phase["peak_stress_pa"]==source["metrics"]["peaks"]["stress_pa"]["stress_pa"]
            assert phase["clipped_commands"]==source["run"]["clipped_commands"]
    assert [r["phases"][0]["clipped_commands"] for r in rows]==[0,11,14,9]
    assert [len(r["phases"][0]["stock_failures"]) for r in rows]==[0,0,1,3]


def test_tampered_source_and_semantic_mismatch(tmp_path):
    for k in study.PINS:
        shutil.copyfile(study.ROOT/study.filename(k),tmp_path/study.filename(k))
    src=study.inputs(tmp_path)
    src[study.SHORT]["reference_sha256"]=src[study.EPISODES[0]]["reference_sha256"]
    with pytest.raises(ValueError,match="Unpaired"):
        study.build(src)
    with (tmp_path/study.filename(study.SHORT)).open("ab") as file:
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


def test_payload_pair_metadata_and_counterexamples():
    data,manifest=study.render()
    a,b,c,d=[json.loads(row) for row in data.splitlines()]
    pair=json.loads(manifest)["matched_payload_pair"]
    assert pair["episodes"]==[a["episode_id"],b["episode_id"]]
    assert a["matched_payload_pair_id"]==b["matched_payload_pair_id"]==pair["pair_id"]
    assert c["matched_payload_pair_id"] is None and d["matched_payload_pair_id"] is None
    assert all(a[k]==b[k] for k in pair["equal_fields"])
    assert pair["payloads_kg"]==[0,.125]
    assert a["eligible"] and not b["eligible"]
    changes={(tuple(x["episodes"])):x["changes"] for x in json.loads(manifest)["other_comparisons"]}
    assert changes[study.ZERO,study.RETIMED]==["payload","first_leg_clock"]
    assert changes[study.RETIMED,study.SHORT]==["design","joint_reference"]
    src=study.inputs(study.ROOT)
    src[study.MATCHED_LOAD]["stages"][0]["run"]["trace"][1]["reference_q_rad"][2]+=.001
    with pytest.raises(ValueError,match="reference clock"):
        study.build(src)
    src=study.inputs(study.ROOT)
    src[study.MATCHED_LOAD]["protocol"]["plant_hz"]=128
    with pytest.raises(ValueError,match="Unmatched payload pair"):
        study.build(src)
