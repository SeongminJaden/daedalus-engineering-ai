import json

from projects.manipulator import embodiment_stepped_datum_frontier_transfer as m


def test_canonical_reproduction():
    assert (json.dumps(m.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==m.ARCHIVE.read_bytes()


def test_sealed_target_and_provenance():
    d=json.loads(m.ARCHIVE.read_bytes())
    _,binding,seal=m.freeze()
    assert seal==d["pre_inference_seal_sha256"] and binding==d["bindings"]
    assert d["task"]["datums_mm"]==[[438,173,32],[461,176,36],[449,191,34]]
    starts=m.source.radial.previous.pinned(m.loaded_trial.ARCHIVE,m.LOADED_SHA)
    for w,c in d["cases"].items():
        assert len(c["marks"])==3
        for i,row in enumerate(c["marks"]):
            assert row["start"]==starts["routes"][w]["own_task_start"]
            assert row["goal_m"]==[v/1000 for v in m.TASK["datums_mm"][i]]
            if row["run"]:
                assert row["run"]["ticks"]==16 and row["run"]["trace_sha256"]==m.source.digest(row["run"]["trace"])
                assert min(min(v.values()) for v in row["training_separation"].values())>=.004
            else:
                assert row["status"] in ("excluded","abstained","ik_failed","blocked")


def test_abstention_missing_and_no_reselection():
    d=json.loads(m.ARCHIVE.read_bytes())
    _,binding,seal=m.freeze()
    for k,b in binding.items():
        assert d["contexts"][k]["frozen_wall"]==b["wall"]
        if b["wall"] is None:
            assert d["contexts"][k]["frozen_status"]=="selector_abstained"
    caps=binding["registered"]["caps"]
    assert m.evaluate([],1.2,caps)["status"]=="unassessed"
    score=m.evaluate([{"status":"abstained","run":None}]*3,1.2,caps)
    assert score["status"]=="failed" and score["unobserved_physics"]==[0,1,2]
    assert m.freeze()[-1]==seal
