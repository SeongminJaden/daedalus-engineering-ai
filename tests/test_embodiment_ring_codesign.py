import json
import pytest
from projects.manipulator import embodiment_ring_codesign as study


def test_seal_and_reproduce_without_fitting(monkeypatch):
    def forbidden(*args):
        pytest.fail("No fitting on evaluation")
    monkeypatch.setattr(study.ancestor,"fit",forbidden)
    d=study.audit()
    assert study.source.digest(d["development"])==d["development_sha256"]
    assert (json.dumps(d,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_selection_only_development_routes_and_equal_candidate_budget():
    latch=json.loads(study.parent.ARCHIVE.read_text())
    clip=json.loads(study.prior.ARCHIVE.read_text())
    props=json.loads(study.br.ARCHIVE.read_text())
    # Limit mass join to immutable design properties, excluding any bracket outcomes.
    props={"cases":{w:{k:c[k] for k in ("design_sha256","release_sha256","forearm_mass_kg")} for w,c in props["cases"].items()}}
    selection=study.development(latch,clip,props)
    assert len(selection["rows"])==4 and all(set(r)=={"latch","clip"} for r in selection["rows"].values())
    assert selection["choices"]=={"baseline":None,"wall_only":None,"gain_only":None,"joint":"4.0/fixed_gain"}
    clip["cases"]["4.0"]["second"]["fixed_gain"]={"status":"abstained","run":None}
    assert study.development(latch,clip,props)["choices"]["joint"] is None


def test_shared_handoff_and_no_evaluation_reselection():
    d=json.loads(study.ARCHIVE.read_text())
    assert d["task_sha256"] not in d["development"]["development_tasks"]
    for w,c in d["cases"].items():
        for g,r in c["second"].items():
            if r["run"] is not None:
                assert c["handoff"]=={k:r["run"]["trace"][0][k] for k in study.rail.STATE}
                assert c["results"][g]["trace_sha256"][1]==study.source.digest(r["run"]["trace"])
    assert d["frozen_selection_outcomes"]["joint"]["evidence"]==d["cases"]["4.0"]["results"]["fixed_gain"]
