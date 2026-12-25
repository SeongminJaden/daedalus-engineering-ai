import copy
import json
import pytest
from projects.manipulator import embodiment_cube_drive_selection as study


def test_byte_regeneration_without_simulation(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Decision consumer must only read evidence")
    monkeypatch.setattr(study.replay,"audit",forbidden)
    result=study.audit()
    assert (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_scenarios_no_replacement_and_abstention_nulls():
    result=json.loads(study.ARCHIVE.read_bytes())
    assert result["unique_executions"]=={"faceplate":4,"tooling_balls":4}
    outcomes=result["frozen_choice_evaluation"]
    assert outcomes["registered"]["score"]["status"]=="eligible"
    assert outcomes["lighter_mass"]["score"]["status"]=="eligible"
    assert outcomes["lower_torque"]["candidate"]==outcomes["registered"]["candidate"]
    assert outcomes["lower_torque"]["score"]["reasons"]==["mark_1_peak_requested_nm"]
    assert len(outcomes["lower_stress"]["score"]["reasons"])==2
    assert outcomes["twenty_percent_torque_reserve"]=={"candidate":None,"score":None}
    frozen=next(r for r in result["development"].values() if r["mode"]=="frozen")
    assert [m["status"] for m in frozen["marks"]]==["abstained","blocked"]
    assert all(m["peak_requested_nm"] is None and m["peak_stress_pa"] is None for m in frozen["marks"])
    assert study.screen(frozen,study.SCENARIOS["registered"])["required"]==2


def test_inclusive_limits_missing_values_and_tie_preference():
    result=json.loads(study.ARCHIVE.read_bytes())
    record=copy.deepcopy(next(r for r in result["development"].values() if r["mode"]=="adapted"))
    caps=(record["mass_kg"],max(m["peak_requested_nm"] for m in record["marks"]),max(m["peak_stress_pa"] for m in record["marks"]))
    assert study.screen(record,caps)["status"]=="eligible"
    assert study.choose({"a":record,"b":dict(record,mode="frozen")},caps)["choice"]=="b"
    record["marks"][0]["peak_stress_pa"]=None
    assert study.choose({"a":record},caps)["choice"] is None
    assert study.screen(record,caps)["status"]=="unassessed"
    with pytest.raises(ValueError):
        study.screen(record,(1,float("nan"),2))
