import json

import pytest

from scripts import encoder_phase_pair as pair


def test_same_fraction_different_phase():
    a = [dict(start=0, end=.5, count=2046), dict(start=.5, end=1, count=2048)]
    b = [dict(start=0, end=.5, count=2048), dict(start=.5, end=1, count=2046)]
    assert pair.overlap(a, b) == dict(neither=0, first_only=.5, second_only=.5, both=0)
    assert pair.overlap(a, a)["both"] == .5
    with pytest.raises(ValueError):
        pair.overlap(a, b[:1])


def test_source_and_crossover():
    root = pair.phase.ROOT
    path = root / "encoder-disk-001.glb"
    with pytest.raises(ValueError):
        pair.report(path, "0"*64)
    result = pair.report(path, pair.SOURCE)
    assert result == json.loads((root / "encoder-web-615-phase-pair.json").read_text())
    for row in result["pairs"]:
        f = row["fractions"]
        assert f["second_only"] == f["both"] == 0
        assert sum(f.values()) == pytest.approx(1.)
    cross = result["web_439_vs_500"]
    assert cross["first_only"] == 0
    assert cross["both"] == pytest.approx(.006684671)
    assert cross["second_only"] == pytest.approx(.652346168)
