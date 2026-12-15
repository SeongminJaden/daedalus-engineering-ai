import json
import math
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from scripts import draw_transfer_shaft as drawing


def test_drawing_matches_qualified_stock_and_archived_svg():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    output = drawing.render_shaft(data)
    assert output == (data/"transfer-shaft.svg").read_text()
    root = ET.fromstring(output)
    report = json.loads((data/"offset-grip-transfer-robust-fit.json").read_text())
    pick = next(s["selected"] for s in report["scenarios"] if s["required_scale"]==1.25)
    od,bore = pick["nominal_od_um"]/1000,pick["bore_um"]/1000
    labels = " ".join(root.itertext())
    assert f"Ø{od:.3f} ± 0.020" in labels and f"Ø{bore:.3f} ± 0.100" in labels
    mass_g = math.pi*(od**2-bore**2)/4*200*7850/1e6
    assert f"{mass_g:.3f} g" in labels and "200 nominal" in labels
    assert float(root.find(".//*[@id='bore']").get("r"))/97 == pytest.approx(bore/od)
    assert float(root.find(".//*[@id='side-outline']").get("height"))/600 == pytest.approx(od/200)


def test_missing_qualified_stock_cannot_produce_drawing(monkeypatch):
    monkeypatch.setattr(drawing,"robust_fit_study",lambda _:{"scenarios":[{"required_scale":1.25,"selected":None}]})
    with pytest.raises(ValueError,match="No shaft qualifies"):
        drawing.render_shaft(None)
