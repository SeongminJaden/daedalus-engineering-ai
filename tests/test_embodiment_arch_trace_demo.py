import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_arch_trace_demo as demo

EXAMPLE = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-arch-trace-demo-v1.json"


def test_example_retains_source_failure_and_original_split():
    record = demo.ingest(EXAMPLE)
    assert record==demo.export(demo.EXAMPLE_RECORD,"unreachable_control")
    assert record["split"]=="held_out" and record["negative_control"]
    assert [r["ik_success"] for r in record["samples"]]==[True,True,False,True]
    assert record["samples"][2]["retained_q_rad"]==record["samples"][1]["retained_q_rad"]
    ordinary = demo.export(demo.EXAMPLE_RECORD,"both")
    assert not ordinary["negative_control"]
    assert ordinary["source_task_id"]==record["source_task_id"]
    assert ordinary["target_sha256"]!=record["target_sha256"]


@pytest.mark.parametrize("change",["split","source_record_id","checkpoint_sha256","design_sha256","missing_knot","action","type"])
def test_reject_even_after_resealing(tmp_path,change):
    doc = json.loads(EXAMPLE.read_text())
    if change=="missing_knot":
        doc["samples"].pop(2)
    elif change=="action":
        doc["samples"][0]["commanded_tool_m"][0]+=.001
    elif change=="type":
        doc["samples"][0]["goal_pass"]=1
    else:
        doc[change]="development"
    del doc["content_sha256"]
    doc["content_sha256"]=demo.family.digest(doc)
    path=tmp_path/"invalid.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        demo.ingest(path)


@pytest.mark.parametrize("text",['{"variant":"both","variant":"both"}','{"x":NaN}','[]'])
def test_reject_malformed(tmp_path,text):
    path=tmp_path/"bad.json"
    path.write_text(text)
    with pytest.raises(ValueError):
        demo.ingest(path)
