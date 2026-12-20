from xml.etree import ElementTree as ET

from scripts.plot_probe_transfer import OUTPUT, draw


def test_report_is_current_and_has_correct_grid_orientation():
    assert draw() == OUTPUT.read_text()
    svg = ET.parse(OUTPUT).getroot()
    labels = {(int(e.get("x")), int(e.get("y"))): e.text for e in svg.findall("{*}text")}
    # X increases to the right. The first archived Z value is at the bottom.
    assert labels[450, 407] == "50"
    assert labels[450, 215] == "19"
    assert labels[642, 215] == "18"
    assert labels[367, 519] == "857 / 1,800 above 5°"
    assert len(svg.findall("{*}rect")) == 76
