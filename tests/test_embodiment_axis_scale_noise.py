import pytest
from projects.manipulator import embodiment_axis_scale_noise as study


def test_noise_pairing_clean_control_and_coverage():
    d = study.report()
    assert (d["training_lessons"],d["evaluation_lessons"]) == (32,18)
    control,*cases = d["cases"]
    for key in ("regression","radial"):
        reference = study.fmt.read(study.fmt.ROOT,*study.CLEAN)["results"]["sensor_scale_xyz"]["summary"]["adapted_"+key]
        assert control["summary"]["clean_"+key] == reference
    for case in cases:
        assert [r["lesson_sha256"] for r in case["rows"]] == [r["lesson_sha256"] for r in control["rows"]]
        assert case["rows"][0]["observed_local_m"] != control["rows"][0]["observed_local_m"]
    assert all(v["issued"]+v["abstained"]==72 for v in d["pooled_noisy"].values())
    assert d["models"]["clean"]["body"]["training_pairs"] != d["models"]["noisy"]["body"]["training_pairs"]


def test_evaluation_seed_cannot_overlap_training(monkeypatch):
    monkeypatch.setattr(study,"EVALUATION_SEEDS",(study.TRAIN_SEED,))
    with pytest.raises(ValueError,match="seed"):
        study.report()


def test_preserve_missing_commands():
    out = study.summarize([{"error_m":{"a":None,"b":0.}},{"error_m":{"a":None,"b":None}}])
    assert out["a"]["mean_issued_error_m"] is None
    assert out["b"]["issued"] == out["b"]["abstained"] == 1
