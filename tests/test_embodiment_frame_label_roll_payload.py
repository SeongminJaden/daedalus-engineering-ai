import numpy as np
from projects.manipulator import embodiment_frame_label_roll_payload as study


def test_conditional_start_and_loaded_gravity_difference():
    cfg=study.seq.prior.static.dowel
    donor=study.io.pinned(study.seq.prior.replay.source.NOMINAL)
    arm=cfg.sim.source.transfer.wall.section_arm(cfg.sim.source.radial.bc._changed_forearm_length(
        cfg.sim.source.radial.bc.build_arm(),-.02),tuple(donor["section_mm"]))
    q=donor["release"]["q_rad"]
    state=dict(q_rad=q,qd_rad_s=[0.]*len(q),reference_q_rad=q)
    effort=lambda m:np.asarray(study.initial_request(arm,state,donor["identity"]["inertia_kg_m2"],m))
    delta=effort(.150)-effort(.125)
    assert np.linalg.norm(delta)>.01
    np.testing.assert_allclose(delta,effort(.125)-effort(.100),atol=1e-11,rtol=0)


def test_static_failure_withholds_dynamics(monkeypatch):
    src=study.seq.prior.static.dowel
    compute=src.endpoint
    def disqualify(*args):
        assert args[-1]["payload_kg"]==.150
        ep=compute(*args)
        ep["eligible"]=False
        return ep
    def forbidden(*args,**kwargs):
        raise AssertionError("Must withhold dynamic run")
    monkeypatch.setattr(src,"endpoint",disqualify)
    monkeypatch.setattr(study.mass_plant,"movement",forbidden)
    d=study.report()
    assert d["status"]=="withheld_static" and d["run"] is None
    assert d["baseline"]["passed"] and d["plan"]["commissioned_payload_kg"]==.125
