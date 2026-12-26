import json
import numpy as np
from core.assembly import joint_torques
from projects.manipulator import embodiment_spacer_disjoint_payload as study


def test_200g_joint_demand_and_reconstructed_plant_step():
    d=json.loads(study.ARCHIVE.read_bytes())
    assert study.replay.payload.MASS==.15 and study.TEST_MASS==d["test_payload_kg"]==.2
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    controller=study.source.transfer.wall.section_arm(donor,(40,80,4.))
    for w,case in d["outcomes"].items():
        plant=study.source.transfer.wall.section_arm(donor,(40,80,float(w)))
        trace=case["movement"]["trace"]
        q,v=map(np.array,(trace[0]["q_rad"],trace[0]["qd_rad_s"]))
        zero=np.zeros(6)
        nominal=study.loaded.payload.torque(controller,q,zero,zero,.2)
        bias=joint_torques(plant,q,2700.)-joint_torques(controller,q,2700.)
        request=np.array(trace[0]["command"]["requested_nm"])
        np.testing.assert_allclose(request,nominal+bias,atol=1e-12)
        assert np.max(np.abs(request-study.loaded.payload.torque(controller,q,zero,zero,.15)-bias))>.01
        j,=[i for i,axis in enumerate(plant.actuated_joints()) if axis.name=="j2_shoulder"]
        solve=study.payload.plant(j,d["rotor_inertia_kg_m2"],.2)
        applied=np.array(trace[0]["command"]["applied_nm"])
        beam=study.loaded.replay.SCHEDULE.parent.beam.beam
        elbow,=[i for i,axis in enumerate(plant.actuated_joints()) if axis.child=="forearm"]
        b=beam.response(plant,beam.section(plant),(q,v,solve(plant,q,v,applied,2700.)),.2,applied,elbow)
        np.testing.assert_allclose(b["peak_stress_pa"],case["movement"]["beam"][0]["stress_pa"],atol=1e-8)
        for _ in range(8):
            q,v=study.loaded.replay.SCHEDULE.servo.midpoint_step(plant,q,v,applied,1/256,plant_acceleration=solve)
        np.testing.assert_array_equal(q,trace[1]["q_rad"])
        np.testing.assert_array_equal(v,trace[1]["qd_rad_s"])


def test_full_state_chain_and_controls():
    d=json.loads(study.ARCHIVE.read_bytes())
    base=study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-spacer-disjoint-pair-v1.json"),d["baseline_sha256"])
    assert d["goals_mm"]==base["task"]["goals_mm"]
    for wall,c in d["outcomes"].items():
        state=d["folded_start"]
        for phase,ticks in (("movement",64),("hold",16)):
            run=c[phase]
            if state is None:
                assert run is None
                continue
            assert run["ticks"]==ticks
            gates=study.rivet.commission.commission.MOTION_GATES if phase=="movement" else run["checks"]
            state=study.corrected.prior.advance(run,state,gates)
        assert c["release"]==state
        for goal,leg,prior,control in zip(d["goals_mm"],c["legs"],base["outcomes"][wall]["legs"],c["control_150g"],strict=True):
            assert leg["goal_m"]==[v/1000 for v in goal] and control["trace_sha256"]==prior["run"]["trace_sha256"]
            if state is None:
                assert leg["status"]=="blocked" and leg["policy"] is leg["run"] is None
            state=study.control16.terminal(leg,state,16)
        assert c["completed"]==(state is not None)


def test_explicit_150g_matches_original_150g_phase():
    d=json.loads(study.ARCHIVE.read_bytes())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    plant,controller=[study.source.transfer.wall.section_arm(donor,(40,80,wall)) for wall in (3.9,4.)]
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=study.source.radial.previous.pinned(study.ARCHIVE.with_name(name),study.prep.commission.PINS[name])
    measure=study.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(plant)
    start=d["folded_start"]
    goal=study.forward_kinematics(plant,start["q_rad"]).tool_position().tolist()
    args=(plant,controller,measure,start,start["reference_q_rad"],goal,1,d["rotor_inertia_kg_m2"],protocol)
    assert study.movement(*args,mass=.15)==study.corrected.movement(*args)
