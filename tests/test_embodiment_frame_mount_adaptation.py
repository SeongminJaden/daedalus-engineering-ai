import numpy as np
import pytest

from projects.manipulator import embodiment_frame_mount_adaptation as study


def test_registered_comparison_and_eval_labels_cannot_change_fit(monkeypatch):
    first = study.report()
    assert first["training_rows"] == 12
    for case in first["cases"].values():
        assert all(value["issued"] == value["total"] == 18 for value in case["summary"].values())
        assert case["summary"]["adapted"]["max_error_m"] < 1e-12
    assert first["cases"]["0"]["summary"]["frozen"]["max_error_m"] < 1e-12
    assert first["cases"]["15"]["summary"]["frozen"]["mean_error_m"] == pytest.approx(.01715285694)
    original = study.demo.load

    def masked(root, ref, teacher):
        rows, teacher_id = original(root, ref, teacher)
        if ref == study.demo.TEST:
            rows = [dict(row, label_m=[0, 0, 0]) for row in rows]
        return rows, teacher_id

    monkeypatch.setattr(study.demo, "load", masked)
    second = study.report()
    for key, case in first["cases"].items():
        assert case["model"] == second["cases"][key]["model"]
        assert second["cases"][key]["summary"]["adapted"]["mean_error_m"] > .01


def test_unobservable_and_reflected_fits_fail():
    with pytest.raises(ValueError, match="Unobservable"):
        study.fit_correction(np.ones((5, 3)), np.ones((5, 3)), 1)
    with pytest.raises(ValueError, match="inconsistent"):
        study.fit_correction(np.eye(3), np.diag([-1, 1, 1]), 1)


def test_support_and_seal():
    demo = study.demo
    train, teacher = demo.load(demo.fmt.ROOT, demo.TRAIN, "source_teacher_sha256")
    base = demo.fit([demo.encode_record(r, demo.TRAIN_FRAME) for r in train], teacher)
    adapter = study.report()["cases"]["15"]["model"]
    assert study.predict(base, adapter, [1, 0, 0], demo.TEST_FRAME) == {"frozen": None, "adapted": None}
    adapter["body"]["rotation"] = np.eye(3).tolist()
    with pytest.raises(ValueError, match="seal"):
        study.predict(base, adapter, [0, 0, 0], demo.TEST_FRAME)
