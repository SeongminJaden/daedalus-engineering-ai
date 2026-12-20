import json
import pytest
from projects.manipulator import embodiment_fixture_section_models as s


def test_geometry_flags_independently_reach_replay(monkeypatch):
    def capture(dims, **options):
        return dims,options
    monkeypatch.setattr(s,"trial",capture)
    for p in (True,False):
        for t in (True,False):
            dims,options=s.replay((p,t))
            assert dims==s.SECTIONS[-1]
            assert options==dict(prefix_updates=49,predictor_uses_plant=p,torque_uses_plant=t)


def test_archive_control_common_scores_and_factorial():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-models-v1.json").read_bytes())
    prior=s.ref.frozen("embodiment-fixture-section-prefix-v1.json",s.PREFIX_SHA)
    assert d["cases"][0]["result"]==prior["heavy"]
    effects={(tuple(r["predictor_section_mm"]),tuple(r["torque_section_mm"])):r["result"]["transfer_position_rms_m"] for r in d["cases"]}
    light,heavy=s.SECTIONS[0],s.SECTIONS[-1]
    assert len(effects)==4
    mixed=effects[heavy,heavy]-effects[heavy,light]-effects[light,heavy]+effects[light,light]
    assert mixed==pytest.approx(d["position_rms_contrasts_m"]["interaction"],abs=1e-15)
    assert all(row["result"]["observations"]==25 and row["result"]["fit"] is None for row in d["cases"])


def test_payload_and_travel_verdicts():
    spec = s.ref.load_spec((s.ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    d = json.loads((s.ref.ROOT/"embodiment-fixture-section-models-v1.json").read_bytes())
    assert d["controller_payload_kg"] == spec["controller"]["nominal_payload_kg"]
    assert d["plant_payload_kg"] == spec["evaluator_only"]["physical_payload_kg"]
    for i,row in enumerate(d["cases"]):
        result = row["result"]
        assert result["updates"] == 49 and not any(result["clip_counts"])
        assert (result["first_violation"] is None) == (i != 0)
