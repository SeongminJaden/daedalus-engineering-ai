import json

import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT
from scripts.compare_complex_tilt_return import compare, control


def test_identity_and_unknown_source():
    name = "complex-workcell-001.glb"
    result = compare(name, (ROOT / name).read_bytes())
    assert not result["unresolved_sections"]
    assert all(r["changed_bound_sign"] == 0 and r["maximum_absolute_delta_um"] == 0
               for r in result["summaries"])
    with pytest.raises(ValueError, match="Unknown source"):
        compare("unregistered.glb", b"")


def test_shift_and_missing_control():
    result = control()
    saved = json.loads((ROOT / "complex-tilt-return-control-v1.json").read_text())
    assert result == saved
    assert len(result["unresolved_sections"]) == 5
    assert {r["node"] for r in result["unresolved_sections"]} == {"bushing-0-1"}
    assert any(r["changed_bound_sign"] > 0 for r in result["summaries"])
