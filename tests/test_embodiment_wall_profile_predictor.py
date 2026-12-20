from copy import deepcopy
import json

from projects.manipulator import embodiment_wall_profile_predictor as s


def test_only_predictor_geometry_overridden(monkeypatch):
    seen={}
    monkeypatch.setattr(s.bias.prior.pilot, "simulate", lambda n,**kwargs:seen.update(kwargs))
    s.replay([.4,.6,.9,1.])
    assert seen == dict(wall_mm=5.94,indicated_mm=5.92,predictor_matches_physical=True,adoption_fractions=[.4,.6,.9,1.])


def test_incomplete_prefix_retained_as_unknown():
    ref=s.bias.prior.ref
    old=ref.frozen("embodiment-wall-profile-bias-negative-v1.json",s.matrix.NEGATIVE_SHA)["cases"][0]["trial"]
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.bias.prior.CONTROL_SHA)
    short=deepcopy(old)
    short.update(prefix_count=10,sample_count=10,joint_pass=False)
    short["rigid"]["completed"]=False
    c=s.summarize({"fully_biased":old,"predictor_only":short},control)
    assert c["predictor_only"]["prefix_matches_fully_biased"] is None
    assert c["predictor_only"]["failure_reasons"] == ["incomplete_replay"]


def test_five_way_matrix_matches_controls():
    ref=s.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-predictor-v1.json").read_bytes())
    assert d["common_predictor_corrected_prefix_and_fit_verified"]
    assert d["model_walls_mm"]["predictor_only"]==dict(predictor=5.94,torque=5.92,estimator=5.92)
    assert len(d["cases"])==2
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.bias.prior.CONTROL_SHA)
    for i,profile in enumerate(d["cases"]):
        runs={}
        for name,stem in (("matched","screen"),("fully_biased","bias-negative"),("estimator_only","estimator"),("torque_only","torque")):
            runs[name]=ref.frozen(f"embodiment-wall-profile-{stem}-v1.json",d["source_sha256"][name])["cases"][i]["trial"]
        runs["predictor_only"]=profile["trial"]
        assert profile["comparison"]==s.summarize(runs,control)
