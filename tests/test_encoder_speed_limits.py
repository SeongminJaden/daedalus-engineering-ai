import json
import numpy as np
import pytest

from scripts.encoder_speed_limits import ROOT, PITCH_UM, SLOTS, transitions


def test_integer_crossings_reconstructed_from_export_widths():
    data = json.loads((ROOT/"encoder-web-615-speed.json").read_bytes())
    assert not data["results"]["source"]["events"]
    result = data["results"]["job_615"]
    arcs = np.arange(SLOTS)[:,None]+[0.,.5]
    for event in result["events"]:
        i = event["period"]
        arcs[i,1] = i+event["width_um"]/PITCH_UM
    fields = ("period","short_rpm","missing_rpm")
    assert [[e[k] for k in fields] for e in transitions(arcs)] == [
        [96,3339,5997], [154,3490,6049], [225,3157,5935],
        [352,3339,5997], [410,3490,6049], [481,3157,5935]]
    checks = {r["rpm"]:r for r in result["checks"]}
    assert checks[3156]["continuous_count"] == 2048
    assert checks[3157]["continuous_count"] == 2040
    assert checks[3490]["continuous_count"] == 2024
    assert not checks[5934]["missing"]
    assert checks[5935]["missing"] == [225,481]


def test_reject_initially_short_opening():
    arcs = np.arange(SLOTS)[:,None]+[0.,.5]
    arcs[0,1] = .24
    with pytest.raises(ValueError,match="start above"):
        transitions(arcs)
