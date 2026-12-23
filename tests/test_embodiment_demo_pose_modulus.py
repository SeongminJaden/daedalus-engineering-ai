import json
import numpy as np
import pytest
from projects.manipulator import embodiment_demo_pose_modulus as m

beam=m.beam
base=beam.payload.base


def test_archive_bytes_and_baseline():
    old=beam.payload.load(m.PARENT,m.SHA)
    computed=m.study()
    path=base.tracking.parent.source.DATA/"embodiment-demo-pose-modulus-v1.json"
    assert path.read_bytes()==(json.dumps(computed,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    for c,p in zip(computed["cases"],old["cases"],strict=True):
        for row in c["results"]:
            peaks=p["metrics_by_kg"][str(row["mass_kg"])]["peaks"]
            result=row["scenarios"][1]
            assert result["peak_root_stress_pa"]==peaks["peak_stress_pa"]["peak_stress_pa"]
            assert result["tip_local_m"]==peaks["tip_displacement_m"]["tip_local_m"]


def test_beam_replay_at_each_deflection_witness():
    old=beam.payload.load(m.PARENT,m.SHA)
    schedule=beam.payload.load(base.tracking.PARENT,base.tracking.SHA)
    demo=base.tracking.parent.source.demo
    for c,s in zip(old["cases"],schedule["cases"],strict=True):
        arm=demo._changed_forearm_length(demo.build_arm(),c["change_m"])
        section=c["section"]
        for mass,metrics in c["metrics_by_kg"].items():
            peaks=metrics["peaks"]
            witness=peaks["tip_displacement_m"]
            i=witness["interval"]
            q0,q1=[np.array(r["solution"]["q_rad"]) for r in s["records"][i:i+2]]
            t0,t1=[k["t_s"] for k in schedule["knots"][i:i+2]]
            state=base.state(q0,q1,witness["fraction"],t1-t0)
            loads=beam.wrench(arm,*state,float(mass),beam.payload.TCP)
            for factor in m.FACTORS:
                props=(section["length_m"],section["ei_y_nm2"]*factor,section["ei_z_nm2"]*factor)
                answer=beam.beam.response(arm,props,state,float(mass),loads,"effective")
                expected=m.scaled(peaks,section,factor)
                np.testing.assert_allclose(answer["tip_local_m"],expected["tip_local_m"],rtol=2e-14,atol=1e-20)
                assert answer["corner_stress_pa"]==witness["corner_stress_pa"]


def test_unassessed_and_nonphysical_factors():
    assert m.scaled(None,{},1.) is None
    for bad in (0.,-1.,float("nan"),float("inf")):
        with pytest.raises(ValueError,match="factor"):
            m.scaled(None,{},bad)
