import numpy as np

from scripts import screen_app_fiducial_forward_model as model


def test_noiseless_forward_model_and_unobservable_cases():
    for scale in (1, 2, 4):
        result = model.fit("corner", scale, 0, False)
        assert result["status"] == "measured"
        assert np.linalg.norm(result["error_source_px"]) < 1e-6
        assert model.fit("flat", scale, 0)["status"] == "unresolved"
        assert model.fit("edge", scale, 0)["status"] == "unresolved"


def test_noise_is_reproducible():
    assert model.fit("corner", 4, 7) == model.fit("corner", 4, 7)
    assert model.fit("corner", 4, 7) != model.fit("corner", 4, 8)
