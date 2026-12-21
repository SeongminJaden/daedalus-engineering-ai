import json

import numpy as np
import pytest

from scripts.workcell_probe_correction import BREAKS, PARENT, RADIUS, ROOT, archive, height, inputs, lower_gap, scene


def test_continuous_lift_and_crown_control():
    report = json.loads((ROOT/"workcell-web-400-probe-correction.json").read_bytes())
    assert report["breakpoints_mm"] == BREAKS
    lift = report["lift_mm"]
    assert [height(x,lift) for x in BREAKS] == [0,0,.25,.25,0,0]
    for start, end in zip(BREAKS, BREAKS[1:]):
        samples = [height(x,lift) for x in np.linspace(start,end,101)]
        assert (min(samples),max(samples)) == tuple(sorted((samples[0],samples[-1])))
    export = report["cases"]["export"]
    x,y,z = export["original"]["vertex_mm"]
    center = np.array([x,783.6+height(x,report["crown_touch_lift_mm"]),85])+report["contact_offset_mm"]
    assert np.linalg.norm(center-[x,y,z]) == pytest.approx(RADIUS)
    assert .21 < report["crown_touch_lift_mm"] < lift


def test_original_contacts_retained_and_connectors_clear():
    prior = archive("workcell-web-400-probe-route.json", PARENT)
    report = json.loads((ROOT/"workcell-web-400-probe-correction.json").read_bytes())
    sweep, error = inputs()
    tri = scene(ROOT/"complex-workcell-001.glb",sweep["sha256"]["source"])*1000
    for name,c in report["cases"].items():
        before = prior["cases"][name]
        assert c["original"] == before["legs"][9]["ball"]
        assert c["support_lower"] == before["support_lower"]
        assert min(c["piece_lower_mm"]) > .039
        assert c["unchanged_lower_mm"] > .021
    assert report["cases"]["export"]["original"]["status"] == "contact"
    assert lower_gap(tri,np.array([540,783.85,85])-error,np.array([610,783.85,85])+error) > .3
