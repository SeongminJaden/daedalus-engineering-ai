import json
import pytest

from projects.manipulator import embodiment_fixture_refit_blend as study
from projects.manipulator.embodiment_fixture_wrench import ROOT
from projects.manipulator.embodiment_hold_dwell import dwell


def test_blend_preserves_failures():
    for a,b in ((None,.53),(.51,None),(None,None)):
        r=study.blend({"mass_kg":a},{"mass_kg":b})
        assert r["mass_kg"] is None and r["status"]=="unavailable_pair"
    assert study.blend({"mass_kg":.41},{"mass_kg":.63})["mass_kg"]==.52
    with pytest.raises(ValueError):
        study.trial(("panel_rows-01","baseline",0.))


def test_transfer_control_and_mean_from_delayed_fits():
    d=json.loads((ROOT/"embodiment-fixture-refit-blend-v1.json").read_bytes())
    assert not d["included_in_policy_scores"]
    assert {(c["task_id"],c["role"],c["velocity_phase"]) for c in d["cases"]}==set(study.CELLS)
    for c in d["cases"]:
        r=c["blended"]
        early,late=r["fit"],r["hold_fit"]["late_fit"]
        assert early["last_sample_s"]<early["update_s"] and late["last_sample_s"]<late["update_s"]
        assert r["hold_fit"]["mass_kg"]==(early["mass_kg"]+late["mass_kg"])/2
        assert c["transfer_and_fits_verified"] and r["criterion"]==dwell(r["hold_samples"])
