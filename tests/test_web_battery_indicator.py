import pytest

from scripts.prepare_animated_slide import encode, parse
from scripts.web_battery_indicator import build, inspect


def test_status_and_dimmed_emission():
    blob = build()
    assert blob == build()
    result = inspect(blob)
    assert result["bits"] == "1011"
    assert result["linear_green"] == pytest.approx([1, 0, .527115126, 1])
    doc, binary = parse(blob)
    mat, = [m for m in doc["materials"] if "emissiveTexture" in m]
    mat["emissiveFactor"] = [.4, .4, .4]
    assert inspect(encode(doc, binary))["bits"] == "1001"
    del mat["emissiveTexture"]
    with pytest.raises(ValueError, match="Missing emission"):
        inspect(encode(doc, binary))


def test_moved_panel_is_unresolved():
    doc, binary = parse(build())
    panel, = [n for n in doc["nodes"] if n.get("name") == "status"]
    panel["translation"] = [.001, 0, 0]
    with pytest.raises(ValueError, match="Unregistered"):
        inspect(encode(doc, binary))
