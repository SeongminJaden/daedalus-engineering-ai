import pytest

from projects.manipulator import embodiment_annular_tare_route as study


def test_finite_bias_roster_cannot_drop_an_estimate():
    doc=study.io.read(study.io.ROOT,*study.SOURCE)
    assert study.estimates(doc)==["0.335","0.340"]
    doc["resolutions"]["0.005"]["estimates_nm"].pop()
    with pytest.raises(ValueError,match="roster"):
        study.estimates(doc)


def test_reuse_true_prefix_handoff_rejects_cross_estimate_suffix():
    doc=study.io.read(study.io.ROOT,*study.SOURCE)
    bias=study.io.read(study.io.ROOT,*study.prior.tare.SOURCE)
    ring=study.io.read(study.io.ROOT,*study.prior.previous.returning.ARC)
    prior=ring["cases"]["145.462_mm"]
    one,two=(doc["executions"][k] for k in study.estimates(doc))
    def measure(runs):
        return {"max_arc_distance_m":next(
            row["max_sampled_arc_m"] for d in (one,two) for row in d["segments"] if row["run"] is runs[0])}
    def verify():
        return study.prefix_state(one,prior["segments"],prior["start"],measure,bias["plan"]["caps"],
                                  doc["design"]["mass_kg"],doc["arc_cap_m"])
    end=verify()
    last=one["segments"][-1]["run"]["trace"][-1]
    assert end=={k:last[k] for k in prior["start"]}
    one["segments"][1]=two["segments"][1]
    with pytest.raises(ValueError):
        verify()
