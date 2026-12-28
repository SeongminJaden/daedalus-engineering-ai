import json
from xml.etree import ElementTree as ET

from scripts import workcell_inspection_figure as study


def test_frozen_mask_and_archive():
    svg = study.figure()
    assert svg + "\n" == (study.ROOT / "workcell-web-400-inspection.svg").read_text()
    root = ET.fromstring(svg)
    marks = root.findall(".//{*}rect[@width='28']")
    assert len(marks) == 12
    assert [(int(m.get("x")) - 33) % 320 // 31 for m in marks] == [0, 1, 2, 6]*3
    assert len(root.findall(".//{*}path[@stroke='#bb4127']")) == 56
    assert svg.count("0 of 4 probes blocked") == 2


def test_source_keeps_probe_locations():
    digest = json.loads((study.ROOT / "workcell-web-400.json").read_bytes())["geometry"]["source"]["sha256"]
    svg = study.figure((study.ROOT / "complex-workcell-001.glb", digest))
    assert "LOCAL CANDIDATE" in svg and svg.count("0 of 36 sites blocked") == 3
    assert len(ET.fromstring(svg).findall(".//{*}circle")) == 108
