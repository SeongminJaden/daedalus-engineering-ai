import numpy as np
import pytest

from projects.manipulator import embodiment_key_tray_payload_step as step


@pytest.fixture(scope="module")
def report():
    return step.audit()


def test_same_reference_load_reaches_command_and_motion(report):
    for wall,case in report["cases"].items():
        name,sha=step.frontier.SLOW[wall]
        source=step.frontier.data.dataset.pinned(step.frontier.data.dataset.ROOT/name,sha)
        old=source["legs"][0]["run"]["trace"]
        trace=case["trace"]
        assert len(trace)==len(old)==21
        assert [s["reference_q_rad"] for s in trace]==[s["reference_q_rad"] for s in old]
        assert trace[0]["q_rad"]==old[0]["q_rad"] and trace[0]["qd_rad_s"]==old[0]["qd_rad_s"]
        assert not np.allclose(trace[0]["command"]["requested_nm"],old[0]["command"]["requested_nm"])
        assert not np.allclose(trace[-1]["q_rad"],old[-1]["q_rad"],atol=1e-8,rtol=0)
        commands=[r["command"] for r in trace if r["command"] is not None]
        assert len(commands)==20
        assert case["loaded"]["clipped_ticks"]==sum(bool(c["clipped_joints"]) for c in commands)
        assert case["loaded"]["peak_applied_nm"]==max(abs(x) for c in commands for x in c["applied_nm"])


def test_reject_borrowed_release_or_modified_trace():
    name,sha=step.frontier.SLOW["4.1"]
    record=step.frontier.data.dataset.pinned(step.frontier.data.dataset.ROOT/name,sha)
    record["legs"][0]["start"]["qd_rad_s"][1]+=.01
    with pytest.raises(ValueError,match="release"):
        step.initial(record)


def test_loaded_gates_and_regeneration(report):
    from hashlib import sha256
    for c in report["cases"].values():
        assert c["baseline"]["passed"] and not c["loaded"]["passed"]
        assert {k for k,v in c["loaded"]["checks"].items() if not v}=={"unclipped","peak_stress","peak_request"}
    assert sha256(step.frontier.data.dataset.prior.encoded(report).encode()).hexdigest()==(
        "c98d378148e5ac9df4eae3f5cc8b50bf677b220a5deea546c7cca79c82f15e15")
