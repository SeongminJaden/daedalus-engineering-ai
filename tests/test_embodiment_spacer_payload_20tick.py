import copy
import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_spacer_payload_20tick as study


def test_byte_reproduction():
    encoded=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()


def test_exact_loaded_release_and_policy():
    d=json.loads(study.ARCHIVE.read_bytes())
    parent=study.source.radial.previous.pinned(study.prior_payload.ARCHIVE,d["source_sha256"])
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for w,c in d["outcomes"].items():
        base=parent["outcomes"][w]
        state=base["release"]
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(w)))
        for i,leg in enumerate(c["legs"]):
            if state is not None:
                np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
            else:
                assert leg["status"]=="blocked" and leg["run"] is None
            if i==0:
                assert leg["start"]==base["legs"][i]["start"] and leg["ik"]==base["legs"][i]["ik"]
            state=study.control16.terminal(leg,state,20)
        assert c["control16"]==study.metrics(base,base["legs"],16)
        assert c["trial20"]["completed"]==(state is not None)


def test_global_peak_and_censored_reserve():
    d=json.loads(study.ARCHIVE.read_bytes())
    parent=json.loads(study.prior_payload.ARCHIVE.read_bytes())
    for w,c in d["outcomes"].items():
        base=parent["outcomes"][w]
        rows=[base["movement"],base["hold"]]+[l["run"] for l in c["legs"] if l["run"]]
        peak=max(b["stress_pa"] for run in rows for b in run["beam"])
        assert peak==c["trial20"]["peak_stress_pa"]
        assert c["trial20"]["passes_stress_reserve"]==(c["trial20"]["completed"] and peak<=95000.)
        assert c["trial20"]["episode_planned_s"]-c["control16"]["episode_planned_s"]==.25
        blocked=copy.deepcopy(c["legs"])
        blocked[1].update(status="blocked",start=None,run=None,gates=None)
        assert not study.metrics(base,blocked,20)["passes_stress_reserve"]
