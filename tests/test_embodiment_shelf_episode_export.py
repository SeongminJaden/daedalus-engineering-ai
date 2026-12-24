from collections import Counter
import copy
import json
import pytest
from projects.manipulator import embodiment_shelf_episode_export as audit


def test_export_matches_archive_and_counts_unique_leg_executions():
    r=audit.export()
    assert (json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==audit.ARCHIVE.read_bytes()
    audit.validate(json.loads(audit.ARCHIVE.read_bytes()))
    episodes=r["episodes"]
    assert len({e["id"] for e in episodes})==len(episodes)==6
    steps=[s for e in episodes for s in e["steps"]]
    assert Counter(s["evidence"] for s in steps)==dict(observed=6,diagnostic_invalid_start=2,abstained=1,blocked=6,unassessed=3)
    ids=[s["execution_id"] for s in steps if s["execution_id"] is not None]
    assert len(ids)==len(set(ids))==len(r["executions"])==8
    for e in episodes:
        assert e["group_id"]==r["group_id"] and e["split"]==r["split"]=="held_out"
        assert (e["model_sha256"] is None)==(e["command_source"]=="authored_goal")
        if e["design"]=="short":
            assert set(e["initialization_protocols"])=={"matched_tcp","common_joint"}
        for s in e["steps"]:
            p,*keys=s["source_pointer"]
            row=json.loads((audit.ARCHIVE.parent/p).read_bytes())
            for key in keys:
                row=row[key]
            if s["execution_id"]:
                trace=row["trace_sha256"] if "trace_sha256" in row else row["run"]["trace_sha256"]
                assert s["execution_id"]==trace and r["executions"][trace]["episode_id"]==e["id"]


@pytest.mark.parametrize("fault",["duplicate","training","hardware","split","diagnostic"])
def test_resealed_fabrication_is_refused(fault):
    r=json.loads(audit.ARCHIVE.read_bytes())
    if fault=="duplicate":
        r["episodes"].append(copy.deepcopy(r["episodes"][0]))
    elif fault=="training":
        r["training_use"]="approved"
    elif fault=="hardware":
        r["measured_hardware"]=True
    elif fault=="split":
        r["episodes"][0]["split"]="train"
    else:
        s=next(x for e in r["episodes"] for x in e["steps"] if x["evidence"]=="diagnostic_invalid_start")
        s["evidence"]="observed"
    r["content_sha256"]=audit.digest({k:v for k,v in r.items() if k!="content_sha256"})
    with pytest.raises(ValueError,match="pinned"):
        audit.validate(r)
