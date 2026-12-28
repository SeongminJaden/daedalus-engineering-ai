
import pytest

from projects.manipulator import embodiment_annular_reference_choice as study


def test_registered_outcomes_and_matched_releases():
    doc = study.report()
    d = doc["decisions"]
    assert d["point_to_point"]["selected"] == "125.462_mm/endpoint"
    assert d["sampled_arc"]["selected"] == "125.462_mm/segmented"
    for key in ("sampled_arc_torque_reserve", "sampled_arc_stress_reserve"):
        assert d[key]["selected"] is None
        assert all(row["status"] == "failed" for row in d[key]["options"].values())
    for arm in study.ARMS:
        a, b = [doc["evidence"][f"{arm}/{ref}"] for ref in study.REFERENCES]
        assert a["release_sha256"] == b["release_sha256"]
        assert len(b["trace_sha256"]) == 4


def test_missing_measured_arc_only_censors_arc_task_and_preserves_gate_failures():
    rows = study.options()
    key = "125.462_mm/segmented"
    row = rows[key]
    assert study.choose({key: row}, arc_m=row["arc_m"])["selected"] == key
    row["arc_m"] = None
    assert study.choose({key: row})["selected"] == key
    d = study.choose({key: row}, arc_m=.001)
    assert d["selected"] is None
    assert all(o["status"] == "unknown" for o in d["options"].values())
    row["observed"] = "failed"
    assert study.choose({key: row})["options"][key]["status"] == "failed"


def test_rejects_tampered_archive_and_invalid_caps(tmp_path):
    (tmp_path / next(iter(study.SOURCES))).write_text("{}")
    with pytest.raises(ValueError, match="Changed source"):
        study.options(tmp_path)
    for cap in (float("nan"), float("inf"), -1.):
        with pytest.raises(ValueError):
            study.choose({}, stress_pa=cap)


@pytest.mark.parametrize("missing", [None, float("nan"), -1., "unknown"])
def test_invalid_evidence_is_unknown(missing):
    rows = study.options()
    key = "125.462_mm/segmented"
    row = rows[key]
    row["mass_kg"] = missing
    assert study.choose({key: row})["options"][key]["status"] == "unknown"
    row["mass_kg"] = 1.
    row["arc_m"] = missing
    assert study.choose({key: row}, arc_m=.001)["options"][key]["status"] == "unknown"
