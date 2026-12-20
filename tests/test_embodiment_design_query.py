import json
import math
import pytest
from projects.manipulator import embodiment_design_query as s


def test_reference_artifact_and_limits():
    out=s.reference_queries()
    assert out==json.loads((s.ref.ROOT/"embodiment-design-query-v1.json").read_bytes())
    assert len(out["reference_scenarios"])==8
    assert sum(r["status"]=="feasible" for r in out["reference_scenarios"])==6
    feasible,infeasible=out["tracking_examples"]
    assert feasible["qualifying_designs"]==feasible["selected"]==["wall-6.10mm-updates-3"]
    assert infeasible["status"]=="infeasible_among_four_designs" and not infeasible["qualifying_designs"]
    assert all(r["violated_constraints"] for r in infeasible["candidates"])


def test_equality_and_predecessor_on_each_axis():
    first=s.query()["candidates"][0]
    args={"mass_cap_kg":first["actual"]["forearm_mass_kg"],"stiffness_cap_nm_rad":first["actual"]["nominal_stiffness_nm_rad"],
          "tracking_cap_m":first["actual"]["worst_transfer_rms_m"]}
    row=s.query(**args)["candidates"][0]
    assert row["qualifies"] and set(row["binding_constraints"])==set(first["actual"])
    for key in args:
        capped=dict(args)
        capped[key]=math.nextafter(capped[key],-math.inf)
        assert not s.query(**capped)["candidates"][0]["qualifies"]
    assert len(s.query()["qualifying_designs"])==4
    assert not s.query(tracking_cap_m=0)["qualifying_designs"]
    for invalid in (-1,math.nan,math.inf):
        with pytest.raises(ValueError,match="finite"):
            s.query(tracking_cap_m=invalid)
