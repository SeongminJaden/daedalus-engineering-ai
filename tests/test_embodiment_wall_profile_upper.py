from copy import deepcopy
import json
from projects.manipulator import embodiment_wall_profile_upper as s


def archives():
    low=s.prior.ref.frozen("embodiment-wall-profile-screen-v1.json",s.LOWER_SHA)
    control=s.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",s.prior.CONTROL_SHA)
    return low,control


def test_incomplete_simulation_kept_and_not_scored():
    low,control=archives()
    old=low["cases"][0]
    interrupted=deepcopy(old["trial"])
    interrupted.update(sample_count=8,joint_pass=False)
    interrupted["rigid"]["completed"]=False
    result=s.compare(old,interrupted,control)
    assert result["fractions"]==old["profile"]["fractions"] and result["lower_verdict"]["all_pass"]
    assert not result["both_sampled_endpoints_pass"] and not result["upper_minus_lower"]


def test_archive_freezes_both_vectors_and_replays_deltas():
    d=json.loads((s.prior.ref.ROOT/"embodiment-wall-profile-upper-v1.json").read_bytes())
    low,control=archives()
    assert d["upper_common_prefix_and_fit_verified"] and d["actual_wall_mm"]==d["indicated_mm"]==5.98
    assert len(d["cases"])==len(low["cases"])==2
    for old,new in zip(low["cases"],d["cases"],strict=True):
        assert new==s.compare(old,new["trial"],control)
        assert new["trial"]["forearm_mass_kg"]==control["worst_manufactured_mass_kg"]
        assert new["trial"]["run"]["width_height_wall_mm"]==[80,100,5.98]
        assert new["trial"]["sample_count"]==768
