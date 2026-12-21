from pathlib import Path
import json
import math
import numpy as np
from projects.manipulator import embodiment_behavior_clone_offroute as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-offroute-v1.json").read_text())


def test_grid_and_screen():
    j=model.study()
    assert j==archive()
    rows=j["cases"]
    assert len(rows)==18 and all(r["feasible"] for r in rows)
    assert sum(r["rejects_all"] for r in rows)==15
    assert [(r["joint"],r["offset_deg"]) for r in rows if r["pareto"]]==[("j4_wrist_roll",x) for x in (30,15,5)]
    for r in rows:
        assert r["travel_rad"]>=0 and r["static_headroom_nm"]>0
        assert min(x["margin_m"] for x in r["sampled_clearance"].values())>0
        assert r["rejects_all"]==all(x["status"] in ("rejected","excluded_joint_travel") for x in r["witness_results"].values())
        assert np.isclose(min(x["lower_nm"] for x in r["witness_results"].values() if x["lower_nm"] is not None)
                          -j["overlap_threshold_nm"],r["worst_margin_nm"])


def test_duration_and_short_detour_criteria():
    top=next(x for x in archive()["cases"] if x["joint"]=="j4_wrist_roll" and x["offset_deg"]==5)
    assert abs(top["worst_margin_nm"]-.02851838)<1e-7
    assert top["added_motion_ticks"]==50
    for r in archive()["cases"]:
        d=math.radians(abs(r["offset_deg"]))
        t=r["added_motion_s"]/2
        assert 1.875*d/t<=1 and 10*d/(math.sqrt(3)*t*t)<=2
        shorter=t-1/48
        assert 1.875*d/shorter>1 or 10*d/(math.sqrt(3)*shorter**2)>2
