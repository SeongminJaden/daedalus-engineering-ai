import json
import math
import pytest

from projects.manipulator import embodiment_rivet_gauge_choice as study


def test_byte_regeneration_without_new_simulation(monkeypatch):
    def forbidden(*args):
        pytest.fail("archived runs suffice")
    monkeypatch.setattr(study.loaded.prior_run, "replay", forbidden)
    result = study.audit()
    assert (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode() == study.ARCHIVE.read_bytes()


def test_geometry_mass_ceiling_and_no_replacement_after_failure():
    result = json.loads(study.ARCHIVE.read_bytes())
    def mass(t_mm):
        t = t_mm / 1000
        area = .04 * .08 - (.04 - 2*t)*(.08 - 2*t)
        return area * result["density_kg_m3"] * result["length_m"]
    for gauge, row in result["grid"].items():
        assert math.isclose(mass(float(gauge)), row["mass_kg"])
    assert math.isclose(mass(result["mass_only_ceiling_mm"]), result["mass_cap_kg"])
    assert result["grid"]["4.5"]["status"] == "over_mass"
    assert result["grid"]["4.5"]["development"] is None
    assert result["development_choice"] == result["commissioned_rivet"]["wall_mm"] == "4.0"
    assert result["commissioned_rivet"]["evidence"]["reasons"] == ["stress_budget"]


def test_development_only_selector_rejects_incomplete_coverage():
    result = json.loads(study.ARCHIVE.read_bytes())
    props = {w: dict(design_sha256=r["design_sha256"], beam=dict(mass_kg=r["mass_kg"]))
             for w, r in result["grid"].items()}
    ids = {w: p["design_sha256"] for w, p in props.items()}
    dev = {"rows": {w+"/fixed_gain": r["development"] for w, r in result["grid"].items() if r["development"]}}
    del dev["rows"]["4.0/fixed_gain"]["latch"]
    rows, selected = study.select(dev, props, ids)
    assert selected is None and rows["4.0"]["status"] == "missing_development"
    ids["3.5"] = ""
    with pytest.raises(ValueError, match="geometry mismatch"):
        study.select(dev, props, ids)
