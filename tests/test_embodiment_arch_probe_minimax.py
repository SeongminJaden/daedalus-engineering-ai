import json
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_probe_minimax as model


def test_no_improving_or_legal_step_retains_start():
    for legal in (lambda _:True, lambda q:bool(np.all(q==0))):
        result=model.poll(np.zeros(6),lambda _:model.metrics([1.]*5),legal)
        assert result["status"]=="no_feasible_decrease" and result["accepted_steps"]==0
        assert result["final_q_rad"]==[0.]*6
    with pytest.raises(ValueError):
        model.poll(np.ones(6), lambda _:None,lambda _:False)


def test_reproduction_feasibility_and_nonincreasing_worst_case():
    doc=model.study()
    fixed=model.prior.frontier.prior.support.grid.fixed
    path=fixed.bc.ROOT/"embodiment-arch-probe-minimax-v1.json"
    assert path.read_bytes()==(json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    arm=fixed.bc.build_arm()
    states=[s for r in doc["rows"] for c in r["designs"] for s in c["states"].values()]
    assert len(states)==72
    for s in states:
        prev=s["initial"]["worst_m"]
        for r in s["rounds"]:
            assert arm.within_limits(r["q_rad"],tol=0.)
            assert r["worst_m"]<prev if r["accepted"] else r["worst_m"]==prev
            prev=r["worst_m"]
        assert prev==max(s["final"]["errors_m"])
        assert prev<=s["comparison"]["optimized"]["worst_m"]+1e-18
    zero,tiny=[c["result"] for c in doc["controls"]]
    assert zero["initial"]==zero["final"] and zero["accepted_steps"]==0
    assert tiny["initial"]["worst_m"]>model.STOP_M
    assert tiny["final"]["worst_m"]<=tiny["initial"]["worst_m"]<2e-12
