import json
from projects.manipulator import embodiment_fixture_section_weighted as s


def test_failed_runs_retained_in_denominator():
    cases=[dict(task_id="x",velocity_phase=.5,p=dict(at_4s=None,criterion=dict(ever_qualified=False)))]
    result=s.summarize(cases,"p")
    assert result["assigned"]==1 and result["complete"]==result["dwell_passes"]==0
    assert result["worst_position_norm_m"] is None


def test_fixed_weights_and_paired_observations():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-weighted-v1.json").read_bytes())
    assert len({(c["task_id"],c["velocity_phase"]) for c in d["cases"]})==4
    for c in d["cases"]:
        r=c["weighted"]
        f=r["hold_fit"]
        assert f["mass_kg"]==.75*r["fit"]["mass_kg"]+.25*f["late_fit"]["mass_kg"]
        assert f["late_fit"]==c["blend"]["hold_fit"]["late_fit"]
        assert c["matched_samples"]==384
    for p in d["summary"]:
        assert d["summary"][p]==s.summarize(d["cases"],p)
