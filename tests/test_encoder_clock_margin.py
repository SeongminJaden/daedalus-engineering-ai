import json
import numpy as np
import pytest

from scripts.encoder_clock_margin import ROOT, SLOTS, SAMPLE_NS, closest_pair, phase_counts, scan


def test_clock_interval_can_hide_a_pair():
    arcs = np.arange(SLOTS)[:,None]+[.01,.51]
    arcs[0,1] = .26+.9/128
    gap,offset = closest_pair(arcs)
    assert gap == pytest.approx(.9*SAMPLE_NS)
    assert phase_counts(arcs,128,offsets=[offset]) == {"2046":1}
    assert phase_counts(arcs,128,offsets=[(offset+.5)%1]) == {"2048":1}
    with pytest.raises(ValueError,match="separation"):
        scan(arcs)


def test_export_grid_misses_first_spacing_failure():
    results = json.loads((ROOT/"encoder-web-615-clock.json").read_bytes())["results"]
    assert results["source"]["first_failure_us"] == dict(order=None,spacing=None)
    export = results["job_615"]
    assert export["first_failure_us"] == dict(order=5.27,spacing=4.39)
    checks = {r["exposure_us"]:r for r in export["checks"]}
    assert checks[4.38]["margin_ns"]>0>checks[4.39]["margin_ns"]
    assert checks[4.39]["signed_counts"]=={"2048":64}
    assert checks[4.39]["pair_count"]==2044
    assert checks[5.26]["continuous"]==2048 and checks[5.27]["continuous"]==2040
