from pathlib import Path

import pytest

from projects.manipulator.embodiment_dynamics import assess_motion
from projects.manipulator.embodiment_walls import wall_rows


def test_wrong_rollout_hash_rejected_before_calculation():
    with pytest.raises(ValueError,match="design hash"):
        list(assess_motion([dict(run_id="run",forearm_change_m=0.,design_sha256="wrong")],[10.]*6))


def test_matched_wall_properties_and_tracking():
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    rows = list(wall_rows(data/"embodiment-policy-v1.json",data/"embodiment-return-v1.json",dt=.2,hold_s=.4))
    assert len(rows)==len({r["row_id"] for r in rows})==18
    assert len({r["design_sha256"] for r in rows})==9
    subset = [r for r in rows if r["motion"]["forearm_change_m"]==0 and r["motion"]["braking"]]
    assert len({r["motion"]["final_error_m"] for r in subset})==1
    for r in subset:
        assert r["structure"]["section"]["wall_thickness_m"]==r["wall_mm"]/1000
        assert r["forearm_mass_kg"]==pytest.approx(2700*r["structure"]["length_m"]*(
            .07*.05-(.07-2*r["wall_mm"]/1000)*(.05-2*r["wall_mm"]/1000)))
    assert subset[0]["forearm_com_inertia_kg_m2"][2][2]<subset[2]["forearm_com_inertia_kg_m2"][2][2]
    assert subset[0]["motion"]["peak_static_holding_nm"]<subset[2]["motion"]["peak_static_holding_nm"]
    assert subset[0]["motion"]["sampled_dynamics"]["hold"]["peak_abs_nm"]!=subset[2]["motion"]["sampled_dynamics"]["hold"]["peak_abs_nm"]
