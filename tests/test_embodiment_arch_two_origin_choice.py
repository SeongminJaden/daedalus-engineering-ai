import copy
import hashlib
import json
from projects.manipulator import embodiment_arch_two_origin_choice as study


def test_exact_export_and_evidence():
    r=study.audit()
    assert (json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    for f,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    assert r["decision"]=={"eligible":["short"],"frontier":["short"],"selected":"short"}
    nominal=r["candidates"]["nominal"]
    assert nominal["completed_goals"]==4 and nominal["costs"]["worst_completion_s"] is None
    assert [x["status"] for x in nominal["origins"][1]["sites"]]==["passed","failed","blocked"]


def test_missing_constraint_or_goal_fails_closed():
    r=json.loads(study.transfer.ARCHIVE.read_bytes())
    c=r["cases"]["short"]
    for mutation in ("peak","goal","handoff","missing_run"):
        clone=copy.deepcopy(c)
        if mutation=="peak":
            del clone["sites"][1]["run"]["metrics"]["peaks"]["stress_pa"]
        elif mutation=="goal":
            clone["sites"].pop()
        elif mutation=="handoff":
            del clone["hold"]["terminal_speed_rad_s"]
        else:
            clone["sites"][1]["run"]=None
        view=study.assess(r["task"],clone,clone["motion"],True,r)
        assert view["reasons"] and not view["eligible"] and view["completion_s"] is None


def test_pareto_tradeoff_dominance_and_ties():
    def opt(vals):
        return {"eligible":True,"costs":dict(zip(study.COSTS,vals,strict=True))}
    opts={"a":opt([1,3,2,4]),"b":opt([2,2,2,4]),"c":opt([2,3,2,4]),"d":opt([1,3,2,4])}
    assert study.decide(opts)["frontier"]==["a","b","d"] and study.decide(opts)["selected"]=="a"
    opts["a"]["costs"]["worst_completion_s"]=None
    assert study.decide(opts)["selected"]=="d"
