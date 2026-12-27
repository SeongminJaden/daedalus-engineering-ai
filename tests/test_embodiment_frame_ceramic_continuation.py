import json
import os
from pathlib import Path
from projects.manipulator import embodiment_frame_ceramic_continuation as study


def test_blocked_predecessor_withholds_state():
    d=study.io.pinned(study.PREFIX)
    donor=study.io.pinned(study.seq.prior.replay.source.NOMINAL)
    d["legs"][0]["decisions"]["hull"]["status"]="abstained"
    released=study.releases(d,donor)
    assert released["hull"]==dict(state=None,traces=[])
    assert released["radial"]["state"] is not None


def test_achieved_query_and_gates():
    p=os.environ.get("FRAME_CERAMIC_CONTINUATION_REPORT")
    d=json.loads(Path(p).read_text()) if p else study.audit()
    prefix=study.io.pinned(study.PREFIX)
    assert d["ticks"]==[24]*3 and d["selection"]==prefix["selection"]
    for label,dec in d["decisions"].items():
        if dec["execution"] is not None:
            w=d["runs"][dec["execution"]]
            final=prefix["legs"][-1]
            pred=final["runs"][final["decisions"][label]["execution"]]
            assert w["start"]==pred["end"] and w["start"]!=prefix["initial"]
            assert dec["predecessors"][-1]==pred["run"]["trace_sha256"]
            if w["run"]:
                assert study.io.digest(w["run"]["trace"])==w["run"]["trace_sha256"]
                assert all(w["run"]["trace"][0][k]==v for k,v in w["start"].items())
                assert (dec["status"]=="passed")==all(w["checks"].values())
