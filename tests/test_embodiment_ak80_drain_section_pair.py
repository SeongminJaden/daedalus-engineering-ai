import pytest

from projects.manipulator import embodiment_ak80_drain_section_pair as study


def test_qualified_releases_are_separate_from_encoder_verdict():
    a, b = map(study.drain.enc.io.pinned, (study.THIN, study.THICK))
    assert a["status"] == "withheld_static" and b["status"] == "failed"
    study.verify_pair(a, b)
    assert a["release"] != b["release"]
    a["release"] = b["release"]
    with pytest.raises(ValueError, match="release"):
        study.verify_pair(a, b)


def test_unknown_and_failures_cannot_win():
    cases = {"light": dict(status="withheld_static", run=None),
             "heavy": dict(status="failed")}
    assert study.select(cases) is None
    start = {"q_rad": [0.]*6}
    trace = [start, start]
    run = dict(trace=trace, trace_sha256=study.panel.fmt.digest(trace))
    cases["heavy"] = dict(status="passed", run=run, start=start, checks=dict.fromkeys(study.panel.GATES, True),
                          plan={"design":{"mass_kg":1.19}})
    assert study.select(cases) == "heavy"
    cases["light"].update(status="passed", checks=dict.fromkeys(study.panel.GATES, True))
    with pytest.raises(ValueError, match="Missing passing"):
        study.select(cases)
