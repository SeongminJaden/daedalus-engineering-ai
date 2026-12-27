import copy
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_wall_selection_certificate as study


def test_finite_grid_certificate_and_bottlenecks():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-wall-selection-certificate-v1.json"
    assert result == json.loads(archive.read_bytes())
    registered = result["contexts"]["registered"]
    assert registered["observed"] == registered["required"] == 12 and registered["selected"] == "3.60"
    stress, torque = (registered["bottlenecks"][k] for k in ("stress_pa", "requested_nm"))
    assert (stress["offset_um"], stress["cell"]) == (-10, "yaw_indicator")
    assert stress["margin"] == pytest.approx(23.7987398401)
    assert (torque["offset_um"], torque["cell"]) == (10, "original_relay")
    assert result["contexts"]["combined_reserve"]["selected"] is None


def test_reject_missing_or_nonfinite_grid_evidence():
    coverage, nominal = map(study.io.pinned, (study.CONTROL, study.NOMINAL))
    changed = copy.deepcopy(coverage)
    row = changed["decisions"]["registered"]["both_at_every_cell"]["designs"]["3.60"]
    row["samples"].pop()
    with pytest.raises(ValueError, match="grid"):
        study.summarize(changed, nominal)
    changed = copy.deepcopy(coverage)
    row = changed["decisions"]["registered"]["both_at_every_cell"]["designs"]["3.60"]
    row["samples"][0]["margins"]["stress_pa"] = float("nan")
    with pytest.raises(ValueError, match="margin"):
        study.summarize(changed, nominal)
