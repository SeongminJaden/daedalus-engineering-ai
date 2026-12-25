import pytest

from scripts.audit_web_coordinated_lift import intersection, summarize


def test_interval_intersection():
    assert intersection([[0., .3], [.5, .9]], [[.2, .6]]) == [[.2, .3], [.5, .6]]
    assert intersection([], None) is None
    with pytest.raises(ValueError):
        intersection([[.1, .7], [.5, .8]], [])


def test_shifted_occupancy_and_missing_channel():
    from scripts.prepare_complex_workcell_motion import TRACKS
    def event(a, b):
        return dict(intervals_s=dict(zip(TRACKS, (a, b), strict=True)))
    timing = dict(source=event([[.1, .6]], [[.2, .5]]),
                  supplied=event([[.3, .8]], [[.4, .7]]))
    result = summarize(timing)
    assert result["true_positive_s"] == pytest.approx(.1)
    assert result["missed_s"] == pytest.approx(.2)
    assert result["spurious_s"] == pytest.approx(.2)
    timing["supplied"] = event(None, [])
    assert summarize(timing)["comparison"] == "unavailable"


def test_registered_source_and_dropped_channel():
    from scripts.audit_web_coordinated_lift import audit
    from scripts.audit_web_single_pin_channel import drop_channel
    from scripts.prepare_complex_workcell_motion import TRACKS, build
    source, _ = build()
    identity = audit(source)
    dropped = audit(drop_channel(source, list(TRACKS)[1]))
    assert identity["recall"] == 1
    assert dropped["missed_s"] == pytest.approx(.25)
    assert dropped["recall"] == 0
