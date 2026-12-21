from pathlib import Path
import json
import numpy as np

from projects.manipulator import embodiment_behavior_clone_detour_refit as model


def archive():
    return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-refit-v1.json").read_text())


def test_all_detours_and_achieved_rows():
    j=archive()
    env=model.detour.previous.box.shared.uncertainty.angles.PAIR.envelope
    prior=env.fb.dynamics.load(*model.detour.previous.SOURCE)
    full=env.fb.dynamics.load(*model.detour.previous.box.shared.uncertainty.SOURCE)
    assert {(r["trajectory"],r["offset_deg"]) for r in j["cases"]}=={(k,a) for k in ("2mm","3mm") for a in (5,15,30)}
    for c in j["cases"]:
        assert c["q_rad"][:3]==full["actual"][c["trajectory"]]["q_rad"]
        e=c["exact"]
        assert e["decision"]=="separated" and e["margin_nm"]>c["three_pose_exact_margin_nm"]
        diff=np.subtract(*[x["torque_nm"] for x in e["witnesses"]])
        assert diff.shape==(8,) and abs(max(abs(diff))-e["certified_gap_lower_nm"])<1e-10
        for mode,r in c["bounded"].items():
            assert r["prior_radius_deg"]==prior["cases"][c["trajectory"]][mode]["minimum_tested_witness_radius_deg"]
            if r["verdict"]=="overlap":
                w=r["search"]
                assert w["max_required_noise_nm"]<=j["overlap_threshold_nm"]/2 and len(w["common_corrected_nm"])==8
                assert w["minimum_tested_witness_radius_deg"]<=r["prior_radius_deg"]+1e-6
            elif r["verdict"]=="unresolved":
                assert r["search"]["status"]=="unresolved" and r["conservative_margin_nm"]<=0
            else:
                assert r["conservative_margin_nm"]>0


def test_archive_reproduces():
    assert model.study()==archive()
