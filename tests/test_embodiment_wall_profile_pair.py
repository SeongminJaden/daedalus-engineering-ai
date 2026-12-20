import json

from projects.manipulator import embodiment_wall_profile_pair as s


def test_two_overrides_preserve_biased_estimator(monkeypatch):
    seen={}
    monkeypatch.setattr(s.bias.prior.pilot,"simulate",lambda n,**kwargs:seen.update(kwargs))
    s.replay([.4,.6,.9,1.])
    assert seen==dict(wall_mm=5.94,indicated_mm=5.92,predictor_matches_physical=True,
                      torque_matches_physical=True,adoption_fractions=[.4,.6,.9,1.])


def test_incomplete_history_and_missing_metrics_remain_unknown():
    r=dict(prefix_count=6,prefix_sha256="short")
    old=dict(prefix_count=98,prefix_sha256="full")
    cell=dict(passed=False,fit_mass_kg=None,tracking_margin_m=None,effective_margin_nm_rad=None)
    c=s.difference(r,cell,old,dict(passed=True,fit_mass_kg=.55,tracking_margin_m=0.,effective_margin_nm_rad=36500))
    assert c["prior_pass"] and not c["paired_pass"]
    assert all(c[k] is None for k in ("prefix_matches","fit_mass_change_kg","tracking_margin_change_m","effective_margin_change_nm_rad"))


def test_frozen_five_controls_and_direct_paired_comparisons():
    ref=s.bias.prior.ref
    five=ref.frozen("embodiment-wall-profile-predictor-v1.json",s.FIVE_SHA)
    archive=json.loads((ref.ROOT/"embodiment-wall-profile-pair-v1.json").read_bytes())
    assert archive["common_prefix_and_fit_verified"] and len(archive["cases"])==2
    for i,new in enumerate(archive["cases"]):
        assert new["fractions"]==five["cases"][i]["fractions"]
        cmp=new["comparison"]
        assert {k:v for k,v in cmp.items() if k!="paired"}==five["cases"][i]["comparison"]
        for key,stem in (("matched","screen"),("torque_only","torque")):
            old=ref.frozen(f"embodiment-wall-profile-{stem}-v1.json",five["source_sha256"][key])["cases"][i]["trial"]
            assert new["contrasts"][key]==s.difference(new["trial"],cmp["paired"],old,cmp[key])
        assert new["contrasts"]["matched"]["prefix_matches"]
        assert not new["contrasts"]["torque_only"]["prefix_matches"]
