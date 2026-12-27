import pytest
from projects.manipulator import embodiment_ak70_encoder_shorter_link as experiment


def test_matched_roster_and_changed_link_properties():
    r = experiment.report()
    a,b = r["baseline"],r["candidate"]
    assert [w["seed"] for w in a["rows"]] == [w["seed"] for w in b["rows"]]
    pa,pb = (w["properties"]["beam"] for w in (a,b))
    assert pb["length_m"] == pytest.approx(pa["length_m"]-.020)
    assert pb["mass_kg"]/pa["mass_kg"] == pytest.approx(pb["length_m"]/pa["length_m"])
    assert b["mass_kg"]-a["mass_kg"] == pytest.approx(pb["mass_kg"]-pa["mass_kg"])
    assert not a["selected"] and b["selected"] == experiment.control.choose(b["rows"])
    assert r["candidate_release"] is r["connection"] is r["dynamics"] is None


def test_wrong_actuator_rejected():
    c = experiment.control
    nominal = c.io.pinned(c.loaded.source.AK70)
    nominal["catalog_parts"]["candidate"]["id"]="wrong"
    sim = c.loaded.enc.cam.seq.prior.static.dowel.sim
    with pytest.raises(ValueError,match="lineage"):
        experiment.design_pair(sim.source.transfer.wall,sim.source.radial.bc,nominal)
