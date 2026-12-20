import json
import pytest
from projects.manipulator import embodiment_wall_lower_endpoint as s


def test_default_pilot_and_new_wall_route(monkeypatch):
    calls=[]
    def measure(wall, **kw):
        calls.append((wall,kw))
        return dict(plant_section_mm=(80,100,wall+1),outcome={})
    monkeypatch.setattr(s.pilot,"measure",measure)
    for args in ({},{"wall_mm":5.94}):
        with pytest.raises(ValueError,match="Mismatched"):
            s.pilot.simulate(3,**args)
    assert [c[0] for c in calls]==[6.,5.94]
    assert calls[0][1]==calls[1][1]==dict(matched_controller=True,velocity_phase=0.,support=1827000.,task_id="panel_rows-01",adoption_updates=3)


def test_archived_mass_endpoint_and_stationary_control():
    d=json.loads((s.ref.ROOT/"embodiment-wall-lower-endpoint-v1.json").read_bytes())
    prior=s.ref.frozen("embodiment-intermediate-wall-v1.json",s.PILOT_SHA)
    assert d["physical_section_mm"]==[80,100,5.94] and d["indicated_mm"]==5.94 and d["reading_error_mm"]==0
    assert d["common_prefix_and_fit_verified"] and len(d["cases"])==2
    assert d["worst_manufactured_mass_kg"]<d["forearm_mass_cap_kg"]
    for run,control,delta in zip(d["cases"],prior["cases"],d["lower_minus_6mm_pilot"],strict=True):
        assert run["run"]["width_height_wall_mm"]==[80,100,5.94]
        assert run["sample_count"]==768 and run["forearm_mass_kg"]<=d["worst_manufactured_mass_kg"]
        assert delta["transfer_rms_m"]==run["rigid"]["transfer_rms_m"]-control["rigid"]["transfer_rms_m"]
        expected=run["rigid"]["dwell_pass"] and run["rigid"]["clip_count"]==0 and run["support"]["effective_margin_nm_rad"]>=d["required_margin_nm_rad"]
        assert run["joint_pass"]==expected


def test_tracking_and_support_exclude_different_schedules():
    data=json.loads((s.ref.ROOT/"embodiment-wall-lower-endpoint-v1.json").read_bytes())
    assert [r["updates"] for r in data["cases"]]==[3,4]
    assert [r["rigid"]["transfer_rms_m"]<=.00842 for r in data["cases"]]==[True,False]
    assert [r["joint_pass"] for r in data["cases"]]==[False,True]
    for r in data["cases"]:
        assert r["common_support_peaks"]["displacement_m"]["displacement_m"]<data["displacement_limit_m"]
