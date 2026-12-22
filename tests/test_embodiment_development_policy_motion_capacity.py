import json

import numpy as np
from projects.manipulator import embodiment_development_policy_motion_capacity as study


def archive():
    return json.loads((study.static.budget.bc.ROOT/"embodiment-development-policy-motion-capacity-v1.json").read_text())


def test_all_static_holds_and_nonstationary_samples():
    source = study.static.budget.load(*study.SOURCE)
    for r,p in zip(archive()["results"],source["results"],strict=True):
        assert (r["policy"],r["design_sha256"]) == (p["policy"],p["design_sha256"])
        assert len(r["samples"]) == 3*41
        for s in r["samples"]:
            if s["index"] in (0,40):
                hold=p["holds"][s["segment"] + int(s["index"]==40)]
                assert hold["q_rad"] == s["q_rad"]
                np.testing.assert_allclose(s["unloaded_nm"],hold["unloaded_nm"],atol=1e-11,rtol=0)
                np.testing.assert_allclose(s["unit_nm_per_kg"],hold["slope_nm_per_kg"],atol=1e-11,rtol=0)
        mid = r["samples"][10]
        arm = study.static.budget.bc._changed_forearm_length(study.static.budget.bc.build_arm(),
                    r["forearm_length_m"]-study.static.budget.bc.build_arm().link("forearm").length_m)
        q,v,a = (np.asarray(mid[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
        mat,g,c = study.point_terms(arm,q,v,1.,(0.,0.,0.))
        assert max(abs(mat@a))>.001 and max(abs(c))>.00001
        np.testing.assert_allclose(mid["unit_nm_per_kg"],study.force_slope(arm,q,v,a),rtol=0,atol=1e-6)


def test_nested_capacity_and_direct_boundary():
    for r in archive()["results"]:
        assert r["fine"]["capacity_kg"] <= r["coarse"]["capacity_kg"] <= r["static_capacity_kg"]+1e-10
        for name,stride in (("fine",1),("coarse",2)):
            grid=[s for s in r["samples"] if s["index"]%stride==0]
            base=np.array([s["unloaded_nm"] for s in grid])
            unit=np.array([s["unit_nm_per_kg"] for s in grid])
            cap=r[name]["capacity_kg"]
            assert abs(np.max(abs(base+cap*unit))-10.)<1e-10
            assert np.max(abs(base+(cap+.001)*unit))>10.
            witness=r[name]["witness"]
            assert abs(abs(witness["signed_boundary_nm"])-10)<1e-6
            assert abs(witness["signed_plus_1g_nm"])>10
