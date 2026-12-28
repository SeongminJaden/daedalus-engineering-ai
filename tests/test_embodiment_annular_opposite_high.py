import pytest
from projects.manipulator import embodiment_annular_opposite_high as study


@pytest.mark.parametrize("change",[None,"factors","estimate","release","assembly","lineage"])
def test_matched_high_build_and_start(change):
    high,first,reg=[study.w.io.read(study.w.io.ROOT,*r) for r in
                    (study.HIGH,study.returning.outward.SOURCE,study.returning.outward.first.ik.SOURCE)]
    plan=reg["registration"]
    if change=="factors":
        high["factors"]=[.95,1.05]
    if change=="estimate":
        high["estimate_nm"]="0.338"
    if change=="release":
        first["start"]["qd_rad_s"][0]+=.0001
    if change=="assembly":
        first["design"]["mass_kg"]+=.01
    if change=="lineage":
        high["sources"][study.w.route.prior.previous.returning.ARC[0]]="bad"
    if change:
        with pytest.raises(ValueError):
            study.admit(high,first,plan)
    else:
        assert study.admit(high,first,plan)==first["start"]
