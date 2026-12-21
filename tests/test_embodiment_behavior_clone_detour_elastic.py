import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_elastic as model


def test_one_tick_position_violation_disqualifies_overlapping_windows():
    samples=[dict(rigid_error_m=.000499,corrected_error_m=.000499,rigid_speed_m_s=.001) for _ in range(14)]
    cmds=[dict(channel_residual_nm=[.001,0])]*13
    samples[0]["corrected_error_m"] += .000002
    assert model.screen(samples,cmds,"rigid_error_m")["combined"]==[12,13]
    assert model.screen(samples,cmds,"corrected_error_m")["combined"]==[13]


def test_signed_displacements_window_decisions_and_original_deadlines():
    document=json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-elastic-v1.json").read_text())
    data={k:model.fb.dynamics.load(*s) for k,s in model.structural.SOURCES.items()}
    for wall,stages in document["cases"].items():
        beam=model.structural.beam
        arm=beam.section_arm(beam.split.model.source.matched.inputs()[-2],(50,70,int(wall[0])))
        for stage,r in stages.items():
            base=data[stage]["cases"][wall]
            poses=base["poses"]
            commands=base["commands"]
            if wall=="3mm":
                ext=data["first_extension" if stage=="first_hold" else "destination_extension"]["extended_3mm"]
                poses=poses+ext["poses"]
                commands=commands+ext["commands"]
            assert r["rigid_original_deadline_status"]==base["status"]
            assert len(r["samples"])==len(poses)==len(commands)+1
            for p,s in zip(poses,r["samples"],strict=True):
                assert s["rigid_speed_m_s"]==p["tcp_speed_m_s"]
                assert s["rigid_error_m"]==p["position_error_m"]
                assert np.isclose(s["corrected_error_m"],np.linalg.norm(np.add(s["rigid_residual_m"],s["static_shift_m"])),rtol=0,atol=1e-15)
            direct=beam.evaluate(arm,poses[-1]["q_rad"],.25)["tcp_displacement_world_m"]
            assert direct==r["samples"][-1]["static_shift_m"]
            for key,field in (("rigid","rigid_error_m"),("corrected","corrected_error_m")):
                assert model.screen(r["samples"],commands,field)==r[key+"_windows"]
            assert r["corrected_combined_by_deadline"]==any(t<=72 for t in r["corrected_windows"]["combined"])
