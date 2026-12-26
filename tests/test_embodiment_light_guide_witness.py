import hashlib

import pytest

from projects.manipulator import embodiment_light_guide_witness as study


def test_reproduced_witness_from_achieved_entry():
    report = study.audit()
    entry = study.io.pinned(study.ENTRY)
    run = report["witness"]["run"]
    for key in study.base.STATE:
        assert run["trace"][0][key] == entry["entry"]["run"]["trace"][-1][key]
    assert report["goal_m"] == [.452, .198, .035]
    assert min(report["training_spacing_m"].values()) >= report["spacing_limit_m"]
    assert report["decision"]["branch"] == "frozen_radial"
    assert run["terminal_error_m"] < .001 and run["clipped_commands"] == 0
    assert all(run["checks"].values())
    assert run["peak_requested_nm"] > report["caps"]["requested_torque_nm"]
    assert report["status"] == "failed" and report["result"]["handoff"] is None
    encoded = study.io.io.prior.encoded(report).encode()
    assert hashlib.sha256(encoded).hexdigest() == "660ab57ecfecc7923f099fdfed7301b1ce7c98131a0a2d617f5bd9869ae5d512"


def test_failed_predecessor_has_no_start():
    assert study.achieved_start({"status": "failed"}, {}, {}) is None


def test_false_entry_pass_refused():
    entry = study.io.pinned(study.ENTRY)
    control = study.io.pinned(study.previous.CONTROL)
    entry["entry"]["run"]["checks"]["stock"] = False
    with pytest.raises(ValueError, match="gates or recorded handoff"):
        study.achieved_start(entry, control["identity"], control["caps"])
