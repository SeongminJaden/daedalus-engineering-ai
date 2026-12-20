import json
from itertools import combinations

import pytest

from scripts import workcell_jacket_pitch as s


def test_translation_removes_only_common_motion():
    z = [111-9*i for i in range(8)]
    assert s.fit(z)==[0]*4
    z[0] += .2
    assert s.fit(z)==pytest.approx([.1,0,0,0])
    with pytest.raises(ValueError):
        s.fit(z[::-1])


def test_geometry_archive_against_pairwise_pitch_errors():
    data = json.loads((s.DATA/"workcell-jacket-pitch-v1.json").read_bytes())
    control = json.loads((s.DATA/"workcell-web-400-cable-profiles.json").read_bytes())
    for key in ("source","export"):
        result = data[key]
        assert result["sha256"]==control[key+"_sha256"]
        assert [r["x_mm"] for r in result["sections"]]==list(range(100,1051,5))
        for row in result["sections"]:
            z = row["centers_mm"]
            errors = [max(abs(z[i]-z[j]-9*(j-i)) for i,j in combinations(range(k,k+5),2))/2 for k in range(4)]
            assert errors==pytest.approx(row["residual_mm"])
            if row["x_mm"]==575:
                assert z[1]-z[2]==pytest.approx(control["rows"][0][key]["midpoint_spacing_mm"])
        assert s.summarize(result["sections"],result["sha256"])==result
    assert data["source"]["within_limit"]==764 and data["export"]["within_limit"]==0
