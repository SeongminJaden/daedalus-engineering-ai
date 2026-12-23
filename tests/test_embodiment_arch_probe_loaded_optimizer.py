import json
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_probe_loaded_optimizer as model


def test_archive_limits_objective_and_noop():
    d=model.study()
    fixed=model.prior.frontier.prior.support.grid.fixed
    path=fixed.bc.ROOT/"embodiment-arch-probe-loaded-optimizer-v1.json"
    assert path.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert len(d["rows"])==12
    for row in d["rows"]:
        arm=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        for design in row["designs"]:
            for s in design["states"].values():
                assert s["final"]["objective_m"] <= s["initial"]["objective_m"]
                assert s["final"]["objective_m"] < s["unconditional_objective_m"]
                before=s["initial"]
                for after in s["steps"]:
                    assert arm.within_limits(after["q_rad"],tol=0)
                    assert after["objective_m"] < before["objective_m"]
                    assert np.linalg.norm(np.subtract(after["q_rad"],before["q_rad"])) <= model.STEP_RAD+1e-15
                    before=after
    for c in d["controls"]:
        r=c["result"]
        assert r["accepted_steps"]==0 and r["initial"]==r["final"] and r["status"]=="objective_tolerance"


def test_no_feasible_decrease_retains_state(monkeypatch):
    fixed=model.prior.frontier.prior.support.grid.fixed
    arm=fixed.bc.build_arm()
    q=np.zeros(arm.dof)
    coeff=model.prior.beam.coefficients(arm.link("forearm"))
    monkeypatch.setattr(model,"position_jacobian",lambda *_: np.zeros((3,6)))
    wrench=dict(frame="tool",force_n=[0.]*3,free_couple_nm=[0.]*3,offset_from_tcp_m=[0.]*3)
    r=model.optimize(arm,q,[0.,0.,0.],wrench,coeff)
    assert r["status"]=="no_feasible_decrease" and r["accepted_steps"]==0 and r["initial"]==r["final"]
    assert len(r["trials"])==len(model.SCALES)
    with pytest.raises(ValueError):
        model.optimize(arm,q+100,[0.,0.,0.],wrench,coeff)
