import json
from projects.manipulator import embodiment_wall_profile_schedule_midpoint as s


def test_midpoint_comparison_preserves_signed_errors_and_unknowns():
    assert s.compare(3.,2.1,1.)["inside_endpoint_range"]
    assert s.compare(3.,1.,1.)["actual_minus_linear"]==-1.
    assert not s.compare(1.,3.1,3.)["inside_endpoint_range"]
    assert s.compare(1.,None,3.)["inside_endpoint_range"] is None


def test_physical_midpoint_separate_from_indication(monkeypatch):
    monkeypatch.setattr(s.upper.bias.prior.pilot,"simulate",lambda n,**kwargs:kwargs)
    for cell in s.upper.CELLS:
        kw=s.replay(cell,fractions=[1.])
        assert kw["wall_mm"]==5.96 and kw["velocity_phase"]==cell[1]
        assert kw.get("indicated_mm",5.96)==(5.94 if cell[0]=="torque_only" else 5.96)


def test_frozen_archive_and_endpoint_interpolation_replay():
    ref=s.upper.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-schedule-midpoint-v1.json").read_bytes())
    hi=ref.frozen("embodiment-wall-profile-schedule-upper-v1.json",s.UPPER_SHA)
    lo=ref.frozen("embodiment-wall-profile-schedule-v1.json",d["source_sha256"]["lower"])
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",d["source_sha256"]["limits"])
    assert d["fractions"]==hi["fractions"]==lo["selected"]["fractions"]
    for c in d["cases"]:
        def lookup(a):
            return next(r["trial"] for r in a["cases"] if (r["assignment"],r["velocity_phase"])==(c["assignment"],c["velocity_phase"]))
        vals=list(map(s.metrics,(lookup(lo),c["trial"],lookup(hi))))
        for k in vals[0]:
            assert c["comparisons"][k]==s.compare(*(r[k] for r in vals))
        assert c["verdict"]==s.upper.bias.prior.verdict(c["trial"],control)
