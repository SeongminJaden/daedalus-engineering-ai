import hashlib
import math

from projects.manipulator import embodiment_light_guide_preflight as study


def test_sealed_protocol_and_abstention():
    r=study.audit()
    assert r["candidate"]=="cubemars_ak80_64_kv80/adapted"
    assert r["entry"]["status"]=="abstained" and r["entry"]["decision"]["command_m"] is None
    assert r["entry"]["ik"] is None and r["entry"]["physical"] is None
    assert r["witness"]==dict(status="blocked_by_entry",decision=None,physical=None)
    assert min(c["nearest_historical_goal_m"] for c in r["goal_checks"])>.005
    assert r["nearest_entry_cube_training_delta_m"]>.004
    assert math.isclose(math.dist(*r["protocol"]["goals_mm"]),math.sqrt(257))
    encoded=study.caller.boundary.dataset.io.prior.encoded(r).encode()
    assert hashlib.sha256(encoded).hexdigest()=="1902413e32a8b80afd874d247604c0abbe03b2ebb1dedf5f348a7185691eb2d7"


def test_repeated_bayonet_mark_excluded_before_inference(monkeypatch):
    monkeypatch.setitem(study.TASK,"goals_mm",[[448,172,34],[452,198,35]])
    r=study.audit()
    assert r["goal_checks"][0]["nearest_historical_goal_m"]<1e-12
    assert r["entry"]["status"]=="excluded_goal" and r["entry"]["decision"] is None
    assert r["witness"]["decision"] is None
