import xml.etree.ElementTree as ET

import pytest

from scripts import render_gate_contact_evidence as evidence


def test_witness_frames_and_svg():
    blob = evidence.bounds.obstruction_control()
    rows = evidence.frames(blob)
    assert [r["surface_hit"] for r in rows] == [False, False, True, True]
    assert [r["time_s"] for r in rows] == list(evidence.TIMES)
    root = ET.fromstring(evidence.render(blob))
    ns = {"svg": "http://www.w3.org/2000/svg"}
    assert len(root.findall(".//svg:polygon", ns)) == 12
    assert root.attrib["viewBox"] == "0 0 840 760"
    assert evidence.render(blob) == evidence.render(blob)


def test_invalid_sample_times():
    blob = evidence.bounds.obstruction_control()
    for times in ((), (float("nan"),), (-.01,), (1.01,), tuple(range(13))):
        with pytest.raises(ValueError):
            evidence.frames(blob, times)
