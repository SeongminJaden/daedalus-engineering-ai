import numpy as np
import pytest
from projects.manipulator import embodiment_ak70_task_torque_terms as study


def test_signed_terms_do_not_reconstruct_after_sign_flip_or_nonfinite():
    terms = {"gravity":np.array([2.,1.]), "feedback":np.array([-.1,.2])}
    assert study.verify_request(terms, np.array([1.9,1.2])) < 1e-12
    for bad in (np.array([2.1,1.2]), np.array([np.nan,1.2])):
        with pytest.raises(ValueError, match="reconstruct"):
            study.verify_request(terms, bad)


def test_archived_maximum_and_every_tick_reconstruct():
    result = study.report()
    for task in result["tasks"].values():
        assert task["scalar_torques_verified"] == 384
        assert task["max_residual_nm"] < 1e-12
        w = task["peak"]
        assert w["joint"] == "j2_shoulder"
        assert sum(w["terms_nm"].values()) == pytest.approx(w["requested_nm"], abs=1e-12)
        assert w["margin_nm"] == pytest.approx(result["cap_nm"] - abs(w["requested_nm"]))
