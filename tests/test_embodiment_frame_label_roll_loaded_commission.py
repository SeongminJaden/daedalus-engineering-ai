import pytest
from projects.manipulator import embodiment_frame_label_roll_loaded_commission as study


def sources():
    src=study.seq.prior.replay.source
    return list(map(study.io.pinned,(study.HEAVY,src.NOMINAL,src.parent.PREP)))


def test_independent_commissioning_is_exact_and_mass_specific():
    heavy,donor,prep=sources()
    phases,state=study.verified_release(heavy,donor,prep)
    assert all(p["released"] for p in phases.values())
    assert state==heavy["release"] and state!=donor["release"]
    heavy["task_protocol"]["payload_kg"]=.125
    with pytest.raises(ValueError,match="commissioning"):
        study.verified_release(heavy,donor,prep)


def test_release_velocity_substitution_rejected():
    heavy,donor,prep=sources()
    heavy["release"]["qd_rad_s"]=donor["release"]["qd_rad_s"]
    with pytest.raises(ValueError,match="release"):
        study.verified_release(heavy,donor,prep)


def test_modified_hold_reference_refused():
    heavy,donor,prep=sources()
    heavy["phases"]["hold"]["run"]["source_reference_sha256"]="wrong"
    with pytest.raises(ValueError,match="reference"):
        study.verified_release(heavy,donor,prep)
