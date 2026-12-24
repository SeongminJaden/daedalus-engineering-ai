import pytest
from projects.manipulator import embodiment_short_length_factorial as study


def test_conditional_contrasts_and_incomplete_case():
    assert study.ORDER==(("actual","actual"),("actual","nominal"),("nominal","actual"),("nominal","nominal"))
    effects=study.contrasts([1.,3.,5.,9.])
    assert effects["planner_nominal_minus_actual_at_actual_controller_m"]==4.
    assert effects["planner_nominal_minus_actual_at_nominal_controller_m"]==6.
    assert effects["controller_nominal_minus_actual_at_actual_planner_m"]==2.
    assert effects["controller_nominal_minus_actual_at_nominal_planner_m"]==4.
    assert effects["interaction_m"]==2.
    assert study.contrasts([0.,0.,None,0.]) is None
    assert study.contrasts([3.,3.,3.,3.])["interaction_m"]==0.


def test_mixed_controller_separate_from_beam_plant(monkeypatch):
    plant, controller, endpoint, seed, goal=object(),object(),[.1]*6,[0.]*6,[.5,.1,0.]
    def replay(p,c,s,q,g):
        assert (p,c,s,q,g)==(plant,controller,seed,endpoint,goal)
        return {"trace":"achieved"}
    def beam(p,rigid,stress,tip):
        assert (p,rigid,stress,tip)==(plant,{"trace":"achieved"},1e5,.5e-6)
        return {"status":"pass"}
    monkeypatch.setattr(study.calibration,"replay",replay)
    monkeypatch.setattr(study.calibration.schedule.parent.beam,"evaluate",beam)
    assert study.mixed(plant,controller,seed,endpoint,goal,dict(stress_limit_pa=1e5,tip_displacement_limit_m=.5e-6))[
        "beam"]["status"]=="pass"


def test_source_tamper_refusal(tmp_path):
    file=tmp_path/"changed"
    file.write_text("{}")
    with pytest.raises(ValueError,match="source"):
        study.study(file,file)


def test_stale_protocol_seed_never_becomes_execution_seed(monkeypatch):
    factory=study.factory
    arm=factory._changed_forearm_length(factory.build_arm(),-.02)
    seed=list(study.calibration.lengths.transfer.SEED)
    stale=[0.,-.5,1.,0.,-.5,0.]
    goal=[.499,.152,.001]
    request=study.calibration.lengths.source.gate.adapter.make_request(
        study.forward_kinematics(arm,seed).tool_position().tolist(),goal)
    ds=factory._digest(arm.model_dump(mode="json"))
    gate={"command_m":None}
    protocol={"seed_q_rad":stale}
    row=dict(offset_m=0.,index=0,goal_m=goal,gate=gate,request=request,actual_design_sha256=ds,
             control_sha256=None,result=None,nominal_ik=None)
    ctrl=dict(offset_m=0.,index=0,run_625ms=None,gate=gate,request_sha256=request["request_sha256"],design_sha256=ds)
    archive=dict(rows=[row],ik_controller_design_sha256=ds,frozen_policy_sha256="policy",
                 schedule_sha256=study.calibration.SHA,protocol=protocol)
    schedule=dict(rows=[ctrl],protocol=protocol,model_sha256="policy")
    monkeypatch.setattr(study.calibration.lengths.factorial,"load",lambda path,sha:archive if path=="m" else schedule)
    report=study.study("m","s")
    assert report["inherited_protocol_seed_q_rad"]==stale
    assert report["protocol"]["seed_q_rad"]==seed
    assert report["rows"][0]["contrasts"] is None
