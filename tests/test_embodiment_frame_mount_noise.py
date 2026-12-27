import numpy as np
import pytest

from projects.manipulator import embodiment_frame_mount_noise as study


def test_equal_coverage_and_conditional_errors():
    result = study.report()
    noisy = result["summary"]["noisy_evaluation"]
    assert all((v["issued"], v["abstained"]) == (38, 34) for v in noisy.values())
    for key, expected in (("clean_trained", .0016384401), ("noise_trained", .0016941349),
                          ("frozen", .0155725534)):
        assert noisy[key]["mean_issued_error_m"] == pytest.approx(expected)
    assert result["summary"]["clean_control"]["clean_trained"]["max_issued_error_m"] < 1e-12
    for case in result["cases"]:
        for row in case["rows"]:
            assert all((v is None) == (row["support_margin_m"] < -1e-12) for v in row["error_m"].values())
    for model in result["models"].values():
        rotation = model["body"]["rotation"]
        np.testing.assert_allclose(np.transpose(rotation) @ rotation, np.eye(3), atol=1e-12)
        assert np.linalg.det(rotation) == pytest.approx(1.)


def test_new_evaluation_seed_does_not_change_models(monkeypatch):
    original = study.report()
    monkeypatch.setattr(study, "EVAL_SEEDS", (999,))
    changed = study.report()
    assert original["models"] == changed["models"]
    assert original["cases"][1]["rows"][0]["observed_delta_m"] != changed["cases"][1]["rows"][0]["observed_delta_m"]
    monkeypatch.setattr(study, "EVAL_SEEDS", (study.TRAIN_SEED,))
    with pytest.raises(ValueError, match="disjoint"):
        study.report()
