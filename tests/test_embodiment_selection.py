import json
import pytest
from projects.manipulator.embodiment_selection import ROOT,select


def test_frozen_development_selection_reproduces():
    frozen = json.loads((ROOT/"embodiment-selection-v1.json").read_bytes())
    assert select()==frozen
    assert frozen["eligible_combinations"]==2 and frozen["candidate"]["forearm_change_m"]==-.02
    assert frozen["baseline"]["braking"] and frozen["baseline"]["wall_mm"]==4


@pytest.mark.parametrize("fault",["missing","duplicate","braking","threshold","reserved","policy"])
def test_invalid_coverage_or_protocol(tmp_path,fault):
    rows = [json.loads(line) for line in (ROOT/"embodiment-development-v1.jsonl").read_bytes().splitlines()]
    m = rows[0]["evaluation"]["motion"]
    if fault=="missing":
        rows.pop()
    elif fault=="duplicate":
        rows[-1]=rows[0]
    elif fault=="braking":
        m["braking"]=not m["braking"]
    elif fault=="threshold":
        m["dynamic_limits_nm"]=[20.]*6
    elif fault=="reserved":
        m["split"]="held_out"
    else:
        m["policy_sha256"]="unexpected"
    path=tmp_path/"rows.jsonl"
    path.write_text("\n".join(map(json.dumps,rows)))
    with pytest.raises(ValueError):
        select(path)
