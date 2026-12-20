from copy import deepcopy
import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_matrix as s


def frozen_cells():
    return {(reading,phase):s.transfer.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha)["cases"]
            for name,sha,reading,phase in s.SOURCES}


def test_rank_requires_paired_conditions_and_preserves_failure_ties():
    designs=s.transfer.frozen_ratings()
    cells=frozen_cells()
    with pytest.raises(ValueError,match="six"):
        s.rank(cells,designs)
    cells[6.12,.5]=deepcopy(cells[6.12,0.])
    for cases in cells.values():
        for c in cases:
            c["rigid_metrics"]["transfer_rms_m"]=1.
    assert s.rank(cells,designs)["selected"]==[3,4]
    cells[6.12,.5][0]["joint_pass"]=False
    assert s.rank(cells,designs)["selected"]==[4]
    cells[6.12,.5][1]["joint_pass"]=False
    assert s.rank(cells,designs)["selected"]==[]
    cells[6.12,.5].pop()
    with pytest.raises(ValueError,match="Missing"):
        s.rank(cells,designs)


def test_archive_ranking_and_high_phase_prefix():
    data=json.loads((s.transfer.ref.ROOT/"embodiment-fixture-section-wall-matrix-v1.json").read_bytes())
    cells=frozen_cells()
    cells[6.12,.5]=data["cases"]
    assert data["common_prefit_history_and_fit_verified"]
    for c in data["high_phase_comparisons"]:
        assert c["common_raw_fit_history_and_timing_verified"] and c["common_prefix_verified"]
    result=s.rank(cells,s.transfer.frozen_ratings())
    assert result=={k:data[k] for k in result}
